#!/usr/bin/env python3
"""
OMEGA BANKING CORE CONSOLIDATION SYSTEM
Multi-source financial reconciliation engine.
Reconstructs truth from bank DB, ledger DB, and filesystem snapshots.
"""

import os
import json
import uuid
import hashlib
import datetime
import traceback
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

try:
    import psycopg2
    import psycopg2.extras
    HAS_PSYCOPG2 = True
except ImportError:
    HAS_PSYCOPG2 = False
    print("[WARN] psycopg2 not installed. DB scans will be skipped.")

# ─────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────

BANK_DB_CONFIG = {
    "host":     os.getenv("BANK_DB_HOST",   "localhost"),
    "port":     int(os.getenv("BANK_DB_PORT", "5432")),
    "dbname":   os.getenv("BANK_DB_NAME",   "omega_bank"),
    "user":     os.getenv("BANK_DB_USER",   "postgres"),
    "password": os.getenv("BANK_DB_PASS",   ""),
}

LEDGER_DB_CONFIG = {
    "host":     os.getenv("LEDGER_DB_HOST",   "localhost"),
    "port":     int(os.getenv("LEDGER_DB_PORT", "5432")),
    "dbname":   os.getenv("LEDGER_DB_NAME",   "omega_ledger"),
    "user":     os.getenv("LEDGER_DB_USER",   "postgres"),
    "password": os.getenv("LEDGER_DB_PASS",   ""),
}

FILESYSTEM_ROOTS = [
    os.getenv("FS_ROOT_1", "Omega-Production/omega_bank/"),
    os.getenv("FS_ROOT_2", "Omega-Production/"),
]

GENESIS_WALLET_ID   = "OMEGA_SYSTEM_TREASURY"
GENESIS_WALLET_NAME = "Omega Genesis Treasury (Root Liquidity Anchor)"
CURRENCY            = "USD"

# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────

def _fmt_usd(amount) -> str:
    d = Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"${d:,.2f} USD"

def _sha256(data: str) -> str:
    return hashlib.sha256(data.encode("utf-8")).hexdigest()

def _now_iso() -> str:
    return datetime.datetime.utcnow().isoformat() + "Z"

def _make_entry(credit_account, debit_account, amount, event_type, source, created_at=None) -> dict:
    canonical = f"{credit_account}|{debit_account}|{amount}|{event_type}|{source}"
    return {
        "id":             str(uuid.uuid4()),
        "credit_account": str(credit_account),
        "debit_account":  str(debit_account),
        "amount":         float(amount),
        "currency":       CURRENCY,
        "event_type":     event_type,
        "source":         source,
        "hash":           _sha256(canonical),
        "created_at":     created_at or _now_iso(),
    }

def _db_connect(cfg) -> Optional["psycopg2.connection"]:
    if not HAS_PSYCOPG2:
        return None
    try:
        conn = psycopg2.connect(**cfg)
        conn.autocommit = True
        return conn
    except Exception as e:
        print(f"  [DB CONNECT ERROR] {e}")
        return None

# ─────────────────────────────────────────────
# MODULE 1 — SCAN BANK DB
# ─────────────────────────────────────────────

def scan_bank_db() -> dict:
    """
    Returns:
        {
            "accounts": [ {account_id, owner_name, balance, currency, ...} ],
            "extra_tables": { table_name: [rows] },
            "raw_total": float,
            "error": str|None
        }
    """
    result = {"accounts": [], "extra_tables": {}, "raw_total": 0.0, "error": None}
    print("\n[BANK DB] Connecting to omega_bank …")

    conn = _db_connect(BANK_DB_CONFIG)
    if conn is None:
        result["error"] = "Could not connect to omega_bank"
        print(f"  [SKIP] {result['error']}")
        return result

    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    # ── discover all tables ──────────────────
    cur.execute("""
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = 'public'
        ORDER BY table_name;
    """)
    tables = [r["table_name"] for r in cur.fetchall()]
    print(f"  [BANK DB] Tables found: {tables}")

    # ── primary accounts table ───────────────
    if "accounts" in tables:
        try:
            cur.execute("SELECT * FROM accounts ORDER BY balance DESC NULLS LAST;")
            rows = cur.fetchall()
            for row in rows:
                acct = dict(row)
                # normalise field names defensively
                acct.setdefault("account_id",  acct.get("id") or acct.get("wallet_id") or str(uuid.uuid4()))
                acct.setdefault("owner_name",  acct.get("name") or acct.get("username") or "UNKNOWN")
                acct.setdefault("balance",     0.0)
                acct["balance"] = float(acct["balance"] or 0)
                acct["_source"] = "bank_db"
                result["accounts"].append(acct)
            result["raw_total"] = sum(a["balance"] for a in result["accounts"])
            print(f"  [BANK DB] accounts rows: {len(result['accounts'])}  total: {_fmt_usd(result['raw_total'])}")
        except Exception as e:
            result["error"] = str(e)
            print(f"  [BANK DB] accounts error: {e}")

    # ── any other tables ─────────────────────
    for tname in tables:
        if tname == "accounts":
            continue
        try:
            cur.execute(f"SELECT * FROM {tname} LIMIT 500;")
            result["extra_tables"][tname] = [dict(r) for r in cur.fetchall()]
            print(f"  [BANK DB] extra table '{tname}': {len(result['extra_tables'][tname])} rows")
        except Exception as e:
            print(f"  [BANK DB] could not read '{tname}': {e}")

    conn.close()
    return result


# ─────────────────────────────────────────────
# MODULE 2 — SCAN LEDGER DB
# ─────────────────────────────────────────────

def scan_ledger_db() -> dict:
    """
    Returns:
        {
            "entries": [ ledger_entry dicts ],
            "account_summaries": { account_id: {credits, debits, net} },
            "total_credits": float,
            "total_debits": float,
            "net_liquidity": float,
            "extra_tables": { ... },
            "error": str|None
        }
    """
    result = {
        "entries": [],
        "account_summaries": {},
        "total_credits": 0.0,
        "total_debits":  0.0,
        "net_liquidity": 0.0,
        "extra_tables":  {},
        "error": None,
    }
    print("\n[LEDGER DB] Connecting to omega_ledger …")

    conn = _db_connect(LEDGER_DB_CONFIG)
    if conn is None:
        result["error"] = "Could not connect to omega_ledger"
        print(f"  [SKIP] {result['error']}")
        return result

    cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    # ── discover tables ──────────────────────
    cur.execute("""
        SELECT table_name FROM information_schema.tables
        WHERE table_schema = 'public'
        ORDER BY table_name;
    """)
    tables = [r["table_name"] for r in cur.fetchall()]
    print(f"  [LEDGER DB] Tables found: {tables}")

    # ── primary ledger_entries table ─────────
    if "ledger_entries" in tables:
        try:
            # Introspect columns first to handle schema mismatches
            cur.execute("""
                SELECT column_name FROM information_schema.columns
                WHERE table_name = 'ledger_entries' AND table_schema = 'public';
            """)
            cols = {r["column_name"] for r in cur.fetchall()}
            print(f"  [LEDGER DB] ledger_entries columns: {sorted(cols)}")

            cur.execute("SELECT * FROM ledger_entries ORDER BY created_at ASC NULLS LAST;")
            rows = cur.fetchall()
            for row in rows:
                entry = dict(row)
                # Normalise – ledger uses credit_account / debit_account (NOT wallet_id)
                entry.setdefault("credit_account", entry.get("to_account")   or GENESIS_WALLET_ID)
                entry.setdefault("debit_account",  entry.get("from_account") or GENESIS_WALLET_ID)
                entry["amount"]     = float(entry.get("amount") or 0)
                entry["event_type"] = entry.get("event_type") or "LEDGER"
                entry["_source"]    = "ledger_db"
                result["entries"].append(entry)

            # Per-account summaries
            cur.execute("""
                SELECT
                    credit_account AS account_id,
                    SUM(amount)    AS total_credits
                FROM ledger_entries
                GROUP BY credit_account;
            """)
            for row in cur.fetchall():
                aid = row["account_id"]
                result["account_summaries"].setdefault(aid, {"credits": 0.0, "debits": 0.0, "net": 0.0})
                result["account_summaries"][aid]["credits"] += float(row["total_credits"] or 0)

            cur.execute("""
                SELECT
                    debit_account AS account_id,
                    SUM(amount)   AS total_debits
                FROM ledger_entries
                GROUP BY debit_account;
            """)
            for row in cur.fetchall():
                aid = row["account_id"]
                result["account_summaries"].setdefault(aid, {"credits": 0.0, "debits": 0.0, "net": 0.0})
                result["account_summaries"][aid]["debits"] += float(row["total_debits"] or 0)

            for aid, s in result["account_summaries"].items():
                s["net"] = s["credits"] - s["debits"]

            result["total_credits"] = sum(s["credits"] for s in result["account_summaries"].values())
            result["total_debits"]  = sum(s["debits"]  for s in result["account_summaries"].values())
            result["net_liquidity"] = result["total_credits"] - result["total_debits"]

            print(f"  [LEDGER DB] entries: {len(result['entries'])}  credits: {_fmt_usd(result['total_credits'])}  debits: {_fmt_usd(result['total_debits'])}  net: {_fmt_usd(result['net_liquidity'])}")

        except Exception as e:
            result["error"] = str(e)
            print(f"  [LEDGER DB] error: {e}")
            traceback.print_exc()

    for tname in tables:
        if tname == "ledger_entries":
            continue
        try:
            cur.execute(f"SELECT * FROM {tname} LIMIT 500;")
            result["extra_tables"][tname] = [dict(r) for r in cur.fetchall()]
            print(f"  [LEDGER DB] extra table '{tname}': {len(result['extra_tables'][tname])} rows")
        except Exception as e:
            print(f"  [LEDGER DB] could not read '{tname}': {e}")

    conn.close()
    return result


# ─────────────────────────────────────────────
# MODULE 3 — SCAN FILESYSTEM
# ─────────────────────────────────────────────

FILE_EXTENSIONS = {".json", ".jsonl", ".ndjson", ".log", ".txt", ".csv", ".snapshot", ".dump", ".export"}

def scan_filesystem() -> dict:
    """
    Recursively walks FILESYSTEM_ROOTS.
    Returns:
        {
            "files_found": [ {path, type, data} ],
            "total_file_liquidity": float,
            "normalized_entries": [ ledger_entry dicts ],
            "wallet_hints": [ {identifier, amount, source_file} ]
        }
    """
    result = {
        "files_found":         [],
        "total_file_liquidity": 0.0,
        "normalized_entries":  [],
        "wallet_hints":        [],
    }
    print("\n[FILESYSTEM] Scanning roots …")

    visited = set()

    def _walk(root):
        if not os.path.exists(root):
            print(f"  [FS] Root not found: {root}")
            return
        for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
            for fname in filenames:
                fpath = os.path.join(dirpath, fname)
                real  = os.path.realpath(fpath)
                if real in visited:
                    continue
                visited.add(real)
                ext = os.path.splitext(fname)[1].lower()
                if ext not in FILE_EXTENSIONS:
                    continue
                _process_file(fpath, ext)

    def _process_file(fpath, ext):
        try:
            with open(fpath, "r", encoding="utf-8", errors="replace") as f:
                raw = f.read()
        except Exception as e:
            print(f"  [FS] Cannot read {fpath}: {e}")
            return

        file_record = {"path": fpath, "type": ext, "data": None, "liquidity": 0.0}

        # ── JSON / JSONL ─────────────────────
        if ext in (".json", ".jsonl", ".ndjson"):
            objects = []
            # try single JSON object
            try:
                obj = json.loads(raw)
                objects = obj if isinstance(obj, list) else [obj]
            except json.JSONDecodeError:
                # try JSONL (one JSON per line)
                for line in raw.splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        objects.append(json.loads(line))
                    except Exception:
                        pass

            file_record["data"] = objects
            liquidity, entries, hints = _extract_from_json_objects(objects, fpath)
            file_record["liquidity"] = liquidity
            result["total_file_liquidity"] += liquidity
            result["normalized_entries"].extend(entries)
            result["wallet_hints"].extend(hints)

        # ── CSV / LOG / TXT ──────────────────
        elif ext in (".csv", ".log", ".txt", ".snapshot", ".dump", ".export"):
            liquidity, entries, hints = _extract_from_text(raw, fpath)
            file_record["liquidity"] = liquidity
            result["total_file_liquidity"] += liquidity
            result["normalized_entries"].extend(entries)
            result["wallet_hints"].extend(hints)

        result["files_found"].append(file_record)
        if file_record["liquidity"] != 0.0:
            print(f"  [FS] {fpath}  liquidity: {_fmt_usd(file_record['liquidity'])}")

    def _extract_from_json_objects(objects, fpath):
        liquidity = 0.0
        entries   = []
        hints     = []
        BALANCE_KEYS    = {"balance", "amount", "value", "total", "credit", "debit", "usd_balance", "usd_amount"}
        ACCOUNT_KEYS    = {"account_id", "wallet_id", "id", "user_id", "owner_id", "address", "account"}
        OWNER_KEYS      = {"owner_name", "username", "name", "owner", "user", "handle"}
        CREDIT_KEYS     = {"credit_account", "to_account", "recipient", "destination"}
        DEBIT_KEYS      = {"debit_account", "from_account", "sender", "source_account"}
        EVENT_TYPE_KEYS = {"event_type", "type", "transaction_type", "tx_type"}

        for obj in objects:
            if not isinstance(obj, dict):
                continue

            # amount
            amount = 0.0
            for k in BALANCE_KEYS:
                if k in obj:
                    try:
                        amount = float(obj[k] or 0)
                        break
                    except (TypeError, ValueError):
                        pass

            # account identifier
            acct_id = None
            for k in ACCOUNT_KEYS:
                if k in obj and obj[k]:
                    acct_id = str(obj[k])
                    break

            owner = "UNKNOWN"
            for k in OWNER_KEYS:
                if k in obj and obj[k]:
                    owner = str(obj[k])
                    break

            credit = None
            for k in CREDIT_KEYS:
                if k in obj and obj[k]:
                    credit = str(obj[k])
                    break

            debit = None
            for k in DEBIT_KEYS:
                if k in obj and obj[k]:
                    debit = str(obj[k])
                    break

            event_type = "SNAPSHOT"
            for k in EVENT_TYPE_KEYS:
                if k in obj and obj[k]:
                    event_type = str(obj[k]).upper()
                    break

            created_at = (
                obj.get("created_at") or obj.get("timestamp") or
                obj.get("date")       or obj.get("time")       or _now_iso()
            )

            # If it's a balance snapshot, emit a single-sided entry
            if amount != 0.0:
                credit_acct = credit or acct_id or GENESIS_WALLET_ID
                debit_acct  = debit  or GENESIS_WALLET_ID
                entry = _make_entry(credit_acct, debit_acct, amount, event_type, f"file:{fpath}", created_at)
                entries.append(entry)
                liquidity += amount

            if acct_id:
                hints.append({"identifier": acct_id, "owner": owner, "amount": amount, "source_file": fpath})

        return liquidity, entries, hints

    def _extract_from_text(raw, fpath):
        """
        Best-effort extraction from CSV / log lines.
        Looks for patterns like:  account_id,balance  or  wallet:XXXX amount:YYY
        """
        import re
        liquidity = 0.0
        entries   = []
        hints     = []
        # Pattern: optional id, optional label, a dollar or float amount
        amount_re = re.compile(r"[\$]?([\d]{1,15}(?:[\.,]\d{1,6})?)")
        acct_re   = re.compile(r"([A-Za-z0-9_\-]{6,64})")

        for line in raw.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            amounts = amount_re.findall(line)
            if not amounts:
                continue
            # Use last numeric token as amount
            try:
                amount = float(amounts[-1].replace(",", ""))
            except ValueError:
                continue
            if amount <= 0 or amount > 1e15:
                continue

            accts = acct_re.findall(line)
            acct_id = accts[0] if accts else GENESIS_WALLET_ID

            entry = _make_entry(acct_id, GENESIS_WALLET_ID, amount, "FILE_LOG", f"file:{fpath}")
            entries.append(entry)
            liquidity += amount
            hints.append({"identifier": acct_id, "owner": "UNKNOWN", "amount": amount, "source_file": fpath})

        return liquidity, entries, hints

    for root in FILESYSTEM_ROOTS:
        _walk(root)

    print(f"  [FS] Files processed: {len(result['files_found'])}  total file liquidity: {_fmt_usd(result['total_file_liquidity'])}")
    return result


# ─────────────────────────────────────────────
# MODULE 4 — NORMALIZE ENTITIES
# ─────────────────────────────────────────────

def normalize_entities(bank_data, ledger_data, fs_data) -> list:
    """
    Converts all raw sources into a unified list of normalized ledger_entry dicts.
    """
    print("\n[NORMALIZE] Building unified entry list …")
    entries = []

    # Bank accounts → synthetic opening-balance entries
    for acct in bank_data.get("accounts", []):
        acct_id = acct.get("account_id") or acct.get("id") or GENESIS_WALLET_ID
        balance = float(acct.get("balance") or 0)
        if balance == 0:
            continue
        e = _make_entry(
            credit_account = acct_id,
            debit_account  = GENESIS_WALLET_ID,
            amount         = balance,
            event_type     = "BANK",
            source         = "db:omega_bank",
            created_at     = str(acct.get("created_at") or _now_iso()),
        )
        entries.append(e)

    # Ledger entries (already have credit/debit accounts)
    for le in ledger_data.get("entries", []):
        e = _make_entry(
            credit_account = le.get("credit_account") or GENESIS_WALLET_ID,
            debit_account  = le.get("debit_account")  or GENESIS_WALLET_ID,
            amount         = float(le.get("amount") or 0),
            event_type     = str(le.get("event_type") or "LEDGER").upper(),
            source         = "db:omega_ledger",
            created_at     = str(le.get("created_at") or _now_iso()),
        )
        entries.append(e)

    # Filesystem normalized entries
    entries.extend(fs_data.get("normalized_entries", []))

    # Genesis wallet anchor entry (always present)
    entries.append(_make_entry(
        credit_account = GENESIS_WALLET_ID,
        debit_account  = "VOID",
        amount         = 0.0,
        event_type     = "GENESIS",
        source         = "system",
    ))

    print(f"  [NORMALIZE] Total unified entries: {len(entries)}")
    return entries


# ─────────────────────────────────────────────
# MODULE 5 — BUILD WALLET GRAPH
# ─────────────────────────────────────────────

def build_wallet_graph(bank_data, ledger_data, fs_data) -> dict:
    """
    Merges all identifiers into canonical account objects.
    {
      canonical_id: {
          "canonical_id": str,
          "identifiers": set,
          "owner_names": set,
          "bank_balance": float,
          "ledger_net": float,
          "file_balance": float,
          "is_genesis": bool
      }
    }
    """
    print("\n[WALLET GRAPH] Building unified identity graph …")
    graph = {}

    def _get_or_create(cid):
        if cid not in graph:
            graph[cid] = {
                "canonical_id":  cid,
                "identifiers":   set(),
                "owner_names":   set(),
                "bank_balance":  0.0,
                "ledger_net":    0.0,
                "file_balance":  0.0,
                "is_genesis":    cid == GENESIS_WALLET_ID,
            }
        return graph[cid]

    # Genesis always exists
    _get_or_create(GENESIS_WALLET_ID)["identifiers"].add(GENESIS_WALLET_ID)

    # Bank accounts
    for acct in bank_data.get("accounts", []):
        cid  = acct.get("account_id") or acct.get("id") or GENESIS_WALLET_ID
        node = _get_or_create(cid)
        node["identifiers"].add(cid)
        if acct.get("wallet_id"):
            node["identifiers"].add(acct["wallet_id"])
        if acct.get("username"):
            node["owner_names"].add(acct["username"])
        if acct.get("owner_name"):
            node["owner_names"].add(acct["owner_name"])
        if acct.get("name"):
            node["owner_names"].add(acct["name"])
        node["bank_balance"] += float(acct.get("balance") or 0)

    # Ledger summaries
    for acct_id, summary in ledger_data.get("account_summaries", {}).items():
        node = _get_or_create(acct_id)
        node["identifiers"].add(acct_id)
        node["ledger_net"] += summary["net"]

    # Filesystem hints
    for hint in fs_data.get("wallet_hints", []):
        ident = hint.get("identifier")
        if not ident:
            continue
        node = _get_or_create(ident)
        node["identifiers"].add(ident)
        if hint.get("owner") and hint["owner"] != "UNKNOWN":
            node["owner_names"].add(hint["owner"])
        node["file_balance"] += float(hint.get("amount") or 0)

    print(f"  [WALLET GRAPH] Unique canonical accounts: {len(graph)}")
    return graph


# ─────────────────────────────────────────────
# MODULE 6 — COMPUTE LIQUIDITY
# ─────────────────────────────────────────────

def compute_liquidity(bank_data, ledger_data, fs_data, wallet_graph) -> dict:
    """
    Returns a full liquidity breakdown dict.
    """
    print("\n[LIQUIDITY] Computing totals …")

    bank_total   = bank_data.get("raw_total", 0.0)
    ledger_total = ledger_data.get("net_liquidity", 0.0)
    file_total   = fs_data.get("total_file_liquidity", 0.0)

    # Drift = bank - ledger net (should be 0 in a healthy system)
    drift = bank_total - ledger_total

    # Orphan liquidity = accounts in bank with no ledger trace
    ledger_accounts = set(ledger_data.get("account_summaries", {}).keys())
    orphan_balance  = sum(
        float(a.get("balance") or 0)
        for a in bank_data.get("accounts", [])
        if str(a.get("account_id") or a.get("id", "")) not in ledger_accounts
    )

    # Genesis wallet total = sum of ledger_net for GENESIS_WALLET_ID
    genesis_ledger_net = 0.0
    if GENESIS_WALLET_ID in wallet_graph:
        genesis_ledger_net = wallet_graph[GENESIS_WALLET_ID].get("ledger_net", 0.0)

    # Absorb orphan + drift into genesis
    genesis_total = genesis_ledger_net + orphan_balance + max(drift, 0)

    # TRUE LIQUIDITY
    # Avoid double-counting: use bank as primary, add only file-only sources
    true_liquidity = bank_total + file_total - max(drift, 0)

    result = {
        "bank_total":        bank_total,
        "ledger_total":      ledger_total,
        "file_total":        file_total,
        "drift":             drift,
        "orphan_balance":    orphan_balance,
        "genesis_total":     genesis_total,
        "true_liquidity":    true_liquidity,
    }

    for k, v in result.items():
        print(f"  {k:25s}: {_fmt_usd(v)}")

    return result


# ─────────────────────────────────────────────
# MODULE 7 — DETECT ANOMALIES
# ─────────────────────────────────────────────

def detect_anomalies(bank_data, ledger_data, wallet_graph, liquidity) -> list:
    """
    Returns list of anomaly dicts.
    """
    print("\n[ANOMALIES] Running detection …")
    anomalies = []

    ledger_accounts = set(ledger_data.get("account_summaries", {}).keys())
    seen_ids        = {}

    # Negative balances
    for acct in bank_data.get("accounts", []):
        bal = float(acct.get("balance") or 0)
        cid = str(acct.get("account_id") or acct.get("id") or "")
        if bal < 0:
            anomalies.append({
                "type":    "NEGATIVE_BALANCE",
                "account": cid,
                "detail":  f"Balance is {_fmt_usd(bal)}",
            })
        # Duplicate account IDs
        if cid in seen_ids:
            anomalies.append({
                "type":    "DUPLICATE_ACCOUNT_ID",
                "account": cid,
                "detail":  f"Seen in rows {seen_ids[cid]} and current",
            })
        seen_ids[cid] = cid

    # Orphan bank accounts (in bank but NOT in ledger)
    for acct in bank_data.get("accounts", []):
        cid = str(acct.get("account_id") or acct.get("id") or "")
        if cid and cid not in ledger_accounts:
            anomalies.append({
                "type":    "ORPHAN_BANK_ACCOUNT",
                "account": cid,
                "detail":  f"No ledger trace. Balance: {_fmt_usd(acct.get('balance', 0))}",
            })

    # Ghost ledger accounts (in ledger but NOT in bank)
    bank_ids = {str(a.get("account_id") or a.get("id") or "") for a in bank_data.get("accounts", [])}
    for acct_id in ledger_accounts:
        if acct_id and acct_id not in bank_ids and acct_id != GENESIS_WALLET_ID:
            net = ledger_data["account_summaries"][acct_id]["net"]
            anomalies.append({
                "type":    "GHOST_LEDGER_ACCOUNT",
                "account": acct_id,
                "detail":  f"In ledger only. Net: {_fmt_usd(net)}",
            })

    # Drift anomaly
    drift = liquidity.get("drift", 0.0)
    if abs(drift) > 0.01:
        anomalies.append({
            "type":    "LEDGER_DRIFT",
            "account": "SYSTEM",
            "detail":  f"Bank vs Ledger drift: {_fmt_usd(drift)}",
        })

    # Missing ledger entries (ledger is empty while bank has balance)
    if ledger_data.get("net_liquidity", 0) == 0 and bank_data.get("raw_total", 0) > 0:
        anomalies.append({
            "type":    "EMPTY_LEDGER",
            "account": "SYSTEM",
            "detail":  f"Ledger is empty but bank total is {_fmt_usd(bank_data['raw_total'])}",
        })

    print(f"  [ANOMALIES] Detected: {len(anomalies)}")
    return anomalies


# ─────────────────────────────────────────────
# MODULE 8 — RECONCILE SYSTEM
# ─────────────────────────────────────────────

def reconcile_system(bank_data, ledger_data, fs_data, wallet_graph, liquidity, anomalies) -> dict:
    """
    Produces a single canonical reconciliation state model.
    """
    print("\n[RECONCILE] Merging all sources into canonical state …")

    canonical_accounts = []
    for cid, node in sorted(wallet_graph.items(),
                            key=lambda x: -(x[1]["bank_balance"] + x[1]["ledger_net"] + x[1]["file_balance"])):
        canonical_accounts.append({
            "canonical_id":  cid,
            "identifiers":   sorted(node["identifiers"]),
            "owner_names":   sorted(node["owner_names"]),
            "bank_balance":  node["bank_balance"],
            "ledger_net":    node["ledger_net"],
            "file_balance":  node["file_balance"],
            "net_position":  node["bank_balance"] + node["ledger_net"] + node["file_balance"],
            "is_genesis":    node["is_genesis"],
        })

    # Genesis summary
    genesis_node = wallet_graph.get(GENESIS_WALLET_ID, {})
    genesis_summary = {
        "id":           GENESIS_WALLET_ID,
        "name":         GENESIS_WALLET_NAME,
        "bank_balance": genesis_node.get("bank_balance", 0.0),
        "ledger_net":   genesis_node.get("ledger_net", 0.0),
        "absorbed_orphan": liquidity.get("orphan_balance", 0.0),
        "absorbed_drift":  max(liquidity.get("drift", 0.0), 0.0),
        "total":        liquidity.get("genesis_total", 0.0),
    }

    state = {
        "timestamp":          _now_iso(),
        "canonical_accounts": canonical_accounts,
        "genesis_summary":    genesis_summary,
        "liquidity":          liquidity,
        "anomalies":          anomalies,
        "status":             "CLEAN" if not anomalies else "ANOMALIES_DETECTED",
    }

    print(f"  [RECONCILE] Canonical accounts: {len(canonical_accounts)}  Status: {state['status']}")
    return state


# ─────────────────────────────────────────────
# MODULE 9 — PRINT UNIFIED REPORT
# ─────────────────────────────────────────────

def print_unified_report(state: dict):
    L = state["liquidity"]
    G = state["genesis_summary"]
    accounts  = state["canonical_accounts"]
    anomalies = state["anomalies"]

    SEP  = "═" * 72
    SEP2 = "─" * 72

    print(f"\n{SEP}")
    print(f"  OMEGA BANKING CORE — UNIFIED RECONCILIATION REPORT")
    print(f"  Generated: {state['timestamp']}")
    print(SEP)

    # ── Liquidity Breakdown ──────────────────
    print(f"\n  {'LIQUIDITY BREAKDOWN':}")
    print(f"  {SEP2}")
    print(f"  {'Bank Total (omega_bank)':40s}: {_fmt_usd(L['bank_total'])}")
    print(f"  {'Ledger Net (omega_ledger)':40s}: {_fmt_usd(L['ledger_total'])}")
    print(f"  {'File System Liquidity':40s}: {_fmt_usd(L['file_total'])}")
    print(f"  {'Drift (Bank − Ledger)':40s}: {_fmt_usd(L['drift'])}")
    print(f"  {'Orphan Balance (bank-only accounts)':40s}: {_fmt_usd(L['orphan_balance'])}")
    print(f"  {SEP2}")
    print(f"  {'TRUE LIQUIDITY':40s}: {_fmt_usd(L['true_liquidity'])}")

    # ── Genesis Wallet ───────────────────────
    print(f"\n  {'GENESIS WALLET SUMMARY':}")
    print(f"  {SEP2}")
    print(f"  ID    : {G['id']}")
    print(f"  Name  : {G['name']}")
    print(f"  Bank  : {_fmt_usd(G['bank_balance'])}")
    print(f"  Ledger: {_fmt_usd(G['ledger_net'])}")
    print(f"  Absorbed Orphan : {_fmt_usd(G['absorbed_orphan'])}")
    print(f"  Absorbed Drift  : {_fmt_usd(G['absorbed_drift'])}")
    print(f"  {'GENESIS TOTAL':30s}: {_fmt_usd(G['total'])}")

    # ── Accounts (sorted by net position descending) ──
    print(f"\n  {'CANONICAL ACCOUNT REGISTER':}")
    print(f"  {SEP2}")
    print(f"  {'#':>4}  {'Canonical ID':36s}  {'Owner':20s}  {'Bank':>14}  {'Ledger Net':>14}  {'Net Position':>14}")
    print(f"  {SEP2}")
    for i, acct in enumerate(accounts, 1):
        owner = (acct["owner_names"] or ["—"])[0][:18]
        cid   = acct["canonical_id"][:34]
        genesis_flag = " ★" if acct["is_genesis"] else ""
        print(
            f"  {i:>4}  {cid:<36}{genesis_flag}  {owner:<20}  "
            f"${acct['bank_balance']:>13,.2f}  "
            f"${acct['ledger_net']:>13,.2f}  "
            f"${acct['net_position']:>13,.2f}"
        )

    # ── Anomalies ────────────────────────────
    print(f"\n  {'ANOMALY REPORT':}")
    print(f"  {SEP2}")
    if not anomalies:
        print(f"  ✔  No anomalies detected. System is consistent.")
    else:
        for anom in anomalies:
            print(f"  ⚠  [{anom['type']}] account={anom['account']}  {anom['detail']}")

    # ── Final status ─────────────────────────
    print(f"\n  {SEP2}")
    status_icon = "✔" if state["status"] == "CLEAN" else "⚠"
    print(f"  {status_icon}  SYSTEM STATUS: {state['status']}")
    print(f"  TRUE LIQUIDITY: {_fmt_usd(L['true_liquidity'])}")
    print(f"{SEP}\n")


# ─────────────────────────────────────────────
# MAIN ENTRY POINT
# ─────────────────────────────────────────────

def main():
    print("\n" + "═"*72)
    print("  OMEGA BANKING CORE CONSOLIDATION SYSTEM — STARTING")
    print("═"*72)

    # 1. Scan all sources
    bank_data   = scan_bank_db()
    ledger_data = scan_ledger_db()
    fs_data     = scan_filesystem()

    # 2. Normalize all entities into unified entry list
    _unified_entries = normalize_entities(bank_data, ledger_data, fs_data)

    # 3. Build wallet identity graph
    wallet_graph = build_wallet_graph(bank_data, ledger_data, fs_data)

    # 4. Compute liquidity
    liquidity = compute_liquidity(bank_data, ledger_data, fs_data, wallet_graph)

    # 5. Detect anomalies
    anomalies = detect_anomalies(bank_data, ledger_data, wallet_graph, liquidity)

    # 6. Reconcile everything into canonical state
    state = reconcile_system(bank_data, ledger_data, fs_data, wallet_graph, liquidity, anomalies)

    # 7. Print unified report (CLI + Telegram-ready plain text)
    print_unified_report(state)

    return state


if __name__ == "__main__":
    main()
