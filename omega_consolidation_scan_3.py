
#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════════╗
║        OMEGA FINANCIAL CONSOLIDATION SCANNER  v5               ║
║        SINGLE SOURCE OF TRUTH — ledger_postings canonical      ║
╚══════════════════════════════════════════════════════════════════╝
"""

import psycopg2
import json
from decimal import Decimal
from datetime import datetime, timezone

DB_CONFIGS = [
    {"dbname": "omega_bank",   "user": "omega",   "host": "localhost"},
    {"dbname": "omega_bank",   "user": "u0_a253", "host": "localhost"},
    {"dbname": "omega_ledger", "user": "omega",   "host": "localhost"},
    {"dbname": "omega_ledger", "user": "u0_a253", "host": "localhost"},
]

CANONICAL = {
    "omega_bank": [
        {"table": "ledger_postings",    "id": "posting_id",     "bal": "amount", "tier": 1, "label": "Core Ledger (postings)"},
        {"table": "accounts",           "id": "account_id",     "bal": "balance","tier": 2, "label": "Account Balances"},
        {"table": "wallets",            "id": "wallet_id",      "bal": "balance","tier": 2, "label": "Wallet Balances"},
        {"table": "reserve_segments",   "id": "segment_id",     "bal": "amount", "tier": 3, "label": "Reserve Segments"},
        {"table": "treasury_reserve",   "id": "account_id",     "bal": "balance","tier": 3, "label": "Treasury Reserve"},
        {"table": "currency_treasury",  "id": "treasury_id",    "bal": "balance","tier": 3, "label": "Currency Treasury"},
        {"table": "transactions",       "id": "transaction_id", "bal": "amount", "tier": 4, "label": "Transactions (in-flight)"},
        {"table": "ledger_entries",     "id": "entry_id",       "bal": "amount", "tier": 4, "label": "Ledger Entries"},
        {"table": "pending_holds",      "id": "hold_id",        "bal": "amount", "tier": 4, "label": "Pending Holds"},
        {"table": "authorization_holds","id": "hold_id",        "bal": "amount", "tier": 4, "label": "Auth Holds"},
        {"table": "payment_settlements","id": "settlement_id",  "bal": "amount", "tier": 4, "label": "Settlements"},
    ],
    "omega_ledger": [
        {"table": "ledger_postings",    "id": "posting_id",     "bal": "amount", "tier": 1, "label": "Core Ledger (postings)"},
        {"table": "accounts",           "id": "account_id",     "bal": "balance","tier": 2, "label": "Account Balances"},
        {"table": "ledger_entries",     "id": "entry_id",       "bal": "amount", "tier": 4, "label": "Ledger Entries"},
    ],
}

class C:
    R="\033[0m";B="\033[1m";D="\033[2m";CY="\033[96m"
    GR="\033[92m";YL="\033[93m";RD="\033[91m";BL="\033[94m"
    WH="\033[97m";GD="\033[33m";MG="\033[95m"

W=72
def rule(ch="═"): print(f"{C.CY}{ch*W}{C.R}")
def thin():       print(f"{C.D}{'─'*W}{C.R}")
def hdr(t):       print(f"\n{C.B}{C.CY}{t}{C.R}")
def ok(t):        print(f"  {C.GR}✓{C.R}  {t}")
def warn(t):      print(f"  {C.YL}⚠{C.R}   {t}")
def note(t):      print(f"  {C.D}{t}{C.R}")
def amt(d,w=22):  return f"{C.GD}{d:>{w},.2f}{C.R}"

TIER_NAMES={1:"SOURCE OF TRUTH",2:"ACCOUNT STATE",3:"COLLATERAL / RESERVE",4:"IN-FLIGHT / SETTLEMENT"}
TIER_COL  ={1:C.RD,2:C.YL,3:C.BL,4:C.D}
TIER_TAG  ={1:"T1",2:"T2",3:"T3",4:"T4"}

ACCOUNT_TYPE_COL = {
    "TREASURY":   C.GD,
    "FOUNDER":    C.MG,
    "INVESTMENT": C.BL,
    "CREDIT":     C.CY,
    "SYSTEM":     C.D,
    "RESERVE":    C.BL,
}

def connect(cfg):
    try: return psycopg2.connect(connect_timeout=4, **cfg)
    except psycopg2.OperationalError: return None

def get_cols(cur, tbl):
    cur.execute("SELECT column_name FROM information_schema.columns "
                "WHERE table_schema='public' AND table_name=%s",(tbl,))
    return {r[0] for r in cur.fetchall()}

def tbl_ok(cur, tbl):
    cur.execute("SELECT 1 FROM information_schema.tables "
                "WHERE table_schema='public' AND table_name=%s",(tbl,))
    return bool(cur.fetchone())

def first_col(cur, tbl):
    cur.execute("SELECT column_name FROM information_schema.columns "
                "WHERE table_schema='public' AND table_name=%s "
                "ORDER BY ordinal_position LIMIT 1",(tbl,))
    r=cur.fetchone(); return r[0] if r else None

def fetch_rows(cur, tbl, id_col, bal_col):
    if not tbl_ok(cur,tbl): return []
    c=get_cols(cur,tbl)
    if id_col not in c: id_col=first_col(cur,tbl)
    if not id_col or bal_col not in c: return []
    try:
        cur.execute(f'SELECT "{id_col}","{bal_col}" FROM "{tbl}" '
                    f'WHERE "{bal_col}" IS NOT NULL '
                    f'AND CAST("{bal_col}" AS NUMERIC)!=0')
        return [{"id":str(r[0]),"bal":Decimal(str(r[1]))} for r in cur.fetchall()]
    except Exception as e:
        warn(f"{tbl}: {e}"); return []

def double_entry_check(cur):
    if not tbl_ok(cur,"ledger_postings"): return None
    c=get_cols(cur,"ledger_postings")
    if "amount" not in c: return None
    dir_col=None
    if "direction"  in c: dir_col="direction";  dv,cv="DEBIT","CREDIT"
    elif "entry_type" in c: dir_col="entry_type"; dv,cv="debit","credit"
    if not dir_col:
        cur.execute("SELECT COUNT(*),SUM(amount) FROM ledger_postings")
        rows,gross=cur.fetchone()
        return {"rows":Decimal(str(rows)),"gross":Decimal(str(gross or 0)),
                "debits":None,"credits":None,"net":None}
    try:
        cur.execute(f"""
            SELECT COUNT(*),
                   SUM(amount),
                   SUM(CASE WHEN "{dir_col}"='{dv}' THEN amount ELSE 0 END),
                   SUM(CASE WHEN "{dir_col}"='{cv}' THEN amount ELSE 0 END),
                   SUM(CASE WHEN "{dir_col}"='{dv}' THEN amount ELSE -amount END)
            FROM ledger_postings""")
        r=cur.fetchone()
        return {k:Decimal(str(v)) if v is not None else Decimal(0)
                for k,v in zip(["rows","gross","debits","credits","net"],r)}
    except Exception as e:
        warn(f"Double-entry check: {e}"); return None

def account_net_map(cur):
    """Per account: net balance from ledger_postings using direction col."""
    if not tbl_ok(cur,"ledger_postings"): return []
    c=get_cols(cur,"ledger_postings")
    if "account_id" not in c or "amount" not in c: return []
    dir_col=None
    if "direction"   in c: dir_col="direction";  dv,cv="DEBIT","CREDIT"
    elif "entry_type" in c: dir_col="entry_type"; dv,cv="debit","credit"
    type_col="account_type" if "account_type" in c else None
    type_sel=f'lp."{type_col}"' if type_col else "NULL"
    type_grp=f',lp."{type_col}"' if type_col else ""
    if not dir_col:
        try:
            cur.execute(f"""
                SELECT lp.account_id,{type_sel},
                       NULL,SUM(lp.amount),0,SUM(lp.amount)
                FROM ledger_postings lp
                GROUP BY lp.account_id{type_grp}
                ORDER BY SUM(lp.amount) DESC""")
        except Exception as e:
            warn(f"Account map: {e}"); return []
    else:
        try:
            cur.execute(f"""
                SELECT lp.account_id,
                       {type_sel},
                       NULL AS stated,
                       SUM(CASE WHEN lp."{dir_col}"='{dv}' THEN lp.amount ELSE 0 END),
                       SUM(CASE WHEN lp."{dir_col}"='{cv}' THEN lp.amount ELSE 0 END),
                       SUM(CASE WHEN lp."{dir_col}"='{dv}' THEN lp.amount ELSE -lp.amount END)
                FROM ledger_postings lp
                GROUP BY lp.account_id{type_grp}
                ORDER BY 6 DESC""")
        except Exception as e:
            warn(f"Account map: {e}"); return []
    rows=cur.fetchall()
    return [{"account_id":str(r[0]) if r[0] else "(null)",
             "account_type":str(r[1]) if r[1] else "UNKNOWN",
             "stated":Decimal(str(r[2])) if r[2] else None,
             "debits":Decimal(str(r[3])),
             "credits":Decimal(str(r[4])),
             "net":Decimal(str(r[5]))} for r in rows]

# ─────────────────────────────────────────────────────────────────
def main():
    ts=datetime.now(timezone.utc)
    rule()
    print(f"{C.B}{C.CY}  🔱  OMEGA FINANCIAL CONSOLIDATION SCANNER  v5{C.R}".center(W+20))
    print(f"{C.D}  SINGLE SOURCE OF TRUTH  ·  ledger_postings canonical{C.R}".center(W+10))
    print(f"{C.D}  {ts.strftime('%Y-%m-%d  %H:%M:%S UTC')}{C.R}".center(W+6))
    rule()

    report={"generated_at":ts.isoformat(),"databases":{}}
    grand=Decimal(0); tier1_net=Decimal(0)
    seen_dbs=set(); all_results={}

    for cfg in DB_CONFIGS:
        db=cfg["dbname"]
        if db in seen_dbs: continue
        conn=connect(cfg)
        if conn is None: continue
        seen_dbs.add(db)

        hdr(f"━━  DATABASE: {db}  (as {cfg['user']})")
        cur=conn.cursor()
        db_total=Decimal(0); db_tiers={1:[],2:[],3:[],4:[]}; prev_tier=0

        for entry in CANONICAL.get(db,[]):
            tbl,id_col,bal_col=entry["table"],entry["id"],entry["bal"]
            tier,label=entry["tier"],entry["label"]
            if tier!=prev_tier:
                print(f"\n  {C.B}TIER {tier} — {TIER_NAMES[tier]}{C.R}")
                prev_tier=tier
            rows=fetch_rows(cur,tbl,id_col,bal_col)
            if not rows:
                note(f"  {tbl:<38} (empty / not found)")
                continue
            total=sum(r["bal"] for r in rows)
            db_total+=total
            db_tiers[tier].append({"table":tbl,"label":label,"rows":len(rows),"total":total})
            col=TIER_COL[tier]
            print(f"  {C.B}{TIER_TAG[tier]}{C.R}  {col}{label:<36}{C.R}"
                  f"rows={len(rows):>6}  {amt(total)}")
            if tier==1 and db=="omega_bank": tier1_net+=total

        # ── Double-entry check ────────────────────────────────────
        de=double_entry_check(cur)
        if de:
            print(f"\n  {C.B}Ledger Double-Entry Integrity{C.R}")
            thin()
            print(f"  {'Total posting rows':<34} {de['rows']:>10,.0f}")
            print(f"  {'Gross amount (both sides)':<34} {amt(de['gross'])}")
            if de["debits"] is not None:
                balanced=abs(de["net"])<Decimal("0.01")
                nc=C.GR if balanced else C.RD
                print(f"  {'DEBIT  rows total':<34} {amt(de['debits'])}")
                print(f"  {'CREDIT rows total':<34} {amt(de['credits'])}")
                thin()
                print(f"  {'Net (DEBIT − CREDIT)':<34} "
                      f"{nc}{de['net']:>22,.2f}{C.R}  "
                      f"{'✓ PERFECTLY BALANCED' if balanced else '⚠  IMBALANCE — investigate'}")
                if balanced:
                    net_credit=de["credits"]-de["debits"] if de["net"]<0 else Decimal(0)
                    spendable=de["credits"]
                    print(f"\n  {C.B}{'Spendable credit side':<34}{C.R} "
                          f"{C.GR}{spendable:>22,.2f}{C.R}  ← real net position")

        # ── Per-account net breakdown ─────────────────────────────
        amap=account_net_map(cur)
        if amap:
            print(f"\n  {C.B}Account Net Balances  (from ledger_postings){C.R}")
            thin()
            print(f"  {'Account ID':<38} {'Type':<12} {'Debits':>16} {'Credits':>16} {'NET':>16}")
            thin()
            positive_accounts=[]
            for a in amap:
                if a["net"]==0 and not a["account_id"] or a["account_id"]=="(null)":
                    continue
                tc=ACCOUNT_TYPE_COL.get(a["account_type"],C.WH)
                nc=C.GR if a["net"]>0 else (C.RD if a["net"]<0 else C.D)
                print(f"  {a['account_id']:<38} "
                      f"{tc}{a['account_type']:<12}{C.R} "
                      f"{a['debits']:>16,.2f} "
                      f"{a['credits']:>16,.2f} "
                      f"{nc}{a['net']:>16,.2f}{C.R}")
                if a["net"]>0:
                    positive_accounts.append(a)
            thin()
            total_net=sum(a["net"] for a in amap)
            nc=C.GR if total_net>=0 else C.RD
            print(f"  {'TOTAL NET POSITION':<68} "
                  f"{nc}{total_net:>16,.2f}{C.R}")

            # Summary of positive (credit) accounts only
            if positive_accounts:
                print(f"\n  {C.B}Positive Accounts Summary{C.R}")
                thin()
                for a in positive_accounts:
                    tc=ACCOUNT_TYPE_COL.get(a["account_type"],C.WH)
                    print(f"  {tc}{a['account_type']:<14}{C.R} "
                          f"{a['account_id']:<38}  "
                          f"{C.GR}{a['net']:>18,.2f}{C.R}")
                thin()
                pos_total=sum(a["net"] for a in positive_accounts)
                print(f"  {C.B}{'TOTAL POSITIVE':<54}{C.R}  "
                      f"{C.GR}{C.B}{pos_total:>18,.2f}{C.R}")

        cur.close(); conn.close()
        grand+=db_total
        all_results[db]={"tiers":db_tiers,"db_total":db_total}
        report["databases"][db]={
            "db_total":str(db_total),
            "tiers":{str(t):[{"table":e["table"],"label":e["label"],
                               "rows":e["rows"],"total":str(e["total"])}
                              for e in entries]
                     for t,entries in db_tiers.items()}}
        thin()
        print(f"  {C.B}{'Database subtotal':<44}{C.R} {amt(db_total)}")

    # ── FINAL SUMMARY ─────────────────────────────────────────────
    print(f"\n\n")
    rule()
    print(f"{C.B}{C.CY}  🔱  CANONICAL BALANCE SUMMARY{C.R}".center(W+20))
    rule()
    print(f"\n  {C.D}Tier legend: "
          f"{C.RD}T1=Postings (canonical){C.R}  "
          f"{C.YL}T2=Accounts{C.R}  "
          f"{C.BL}T3=Reserves{C.R}  "
          f"{C.D}T4=In-flight{C.R}")
    thin()
    print(f"\n  {'Source':<22} {'T1 gross':>20} {'All tiers':>20}")
    thin()
    for db,data in all_results.items():
        t1=sum(e["total"] for e in data["tiers"][1])
        print(f"  {db:<22} {C.RD}{t1:>20,.2f}{C.R} {data['db_total']:>20,.2f}")
    rule()
    print(f"\n  {C.B}{'T1 GROSS (both sides)':<36}{C.R} "
          f"{C.YL}{tier1_net:>20,.2f}{C.R}  ← raw posting sum")
    print(f"  {C.B}{'T1 NET (credits only)':<36}{C.R} "
          f"{C.GR}{C.B}{tier1_net/2:>20,.2f}{C.R}  ← real money (balanced ledger)")
    print(f"  {C.B}{'GROSS TOTAL (all tiers)':<36}{C.R} "
          f"{C.GD}{grand:>20,.2f}{C.R}  ← incl. in-flight")
    rule()
    note("  Filesystem JSON files excluded — snapshots/events are metadata.")
    note("  T1 NET = T1 GROSS / 2 only valid when debits == credits (balanced).")

    # ── ANOMALIES ─────────────────────────────────────────────────
    print(f"\n{C.B}🔎  Anomaly Check{C.R}")
    thin()
    issues=[]
    for db,data in all_results.items():
        for tier_entries in data["tiers"].values():
            for e in tier_entries:
                if e["total"]<0:
                    issues.append(f"{C.RD}NEGATIVE{C.R}  {db}.{e['table']}  {e['total']:,.2f}")
    if issues:
        for i in issues: print(f"  {i}")
    else:
        ok("No negative balances across canonical tables.")

    # ── SAVE ──────────────────────────────────────────────────────
    report["canonical_t1_gross"]=str(tier1_net)
    report["canonical_t1_net"]=str(tier1_net/2)
    report["grand_total_all_tiers"]=str(grand)
    fname=f"omega_consolidation_{ts.strftime('%Y%m%d_%H%M%S')}.json"
    with open(fname,"w") as f: json.dump(report,f,indent=2)
    elapsed=(datetime.now(timezone.utc)-ts).total_seconds()
    thin()
    print(f"  {C.D}Completed in {elapsed:.2f}s  ·  Saved → {fname}{C.R}\n")

if __name__=="__main__":
    main()

