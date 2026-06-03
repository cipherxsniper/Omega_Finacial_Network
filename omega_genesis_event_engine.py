from decimal import Decimal
from datetime import datetime, timezone
import hashlib
import json
import uuid


# =========================================================
# 🔱 OMEGA GENESIS EVENT ENGINE (TRUTH ROOT)
# =========================================================

class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return str(obj)
        return super().default(obj)


# ---------------------------
# EVENT STRUCTURE
# ---------------------------

def hash_event(event: dict) -> str:
    """Deterministic event hashing for integrity chain"""
    encoded = json.dumps(event, sort_keys=True).encode()
    return hashlib.sha256(encoded).hexdigest()


def create_event(event_type: str, payload: dict, prev_hash: str = None) -> dict:
    """Append-only ledger event"""
    event = {
        "event_id": str(uuid.uuid4()),
        "type": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "payload": payload,
        "prev_hash": prev_hash or "GENESIS",
    }
    event["hash"] = hash_event(event)
    return event


# ---------------------------
# GENESIS ENGINE
# ---------------------------

class GenesisEngine:
    def __init__(self):
        self.chain = []
        self.state = {
            "accounts": {},
            "identity_graph": {},
        }

    def bootstrap_genesis(self, root_identity: str, initial_supply: str):
        """
        Create root identity node (Thomas Lee Harvey)
        and system-wide genesis liquidity.
        """

        genesis_event = create_event(
            "GENESIS_ROOT",
            {
                "root_identity": root_identity,
                "initial_supply": str(Decimal(initial_supply)),
            }
        )

        self.chain.append(genesis_event)

        # Root identity wallet
        self.state["identity_graph"][root_identity] = {
            "node_type": "ROOT_IDENTITY",
            "linked_wallets": []
        }

        # Treasury wallet seeded
        treasury_id = "OMEGA_TREASURY"

        self.state["accounts"][treasury_id] = Decimal(initial_supply)

        link_event = create_event(
            "LINK_ACCOUNT",
            {
                "identity": root_identity,
                "wallet": treasury_id
            },
            prev_hash=genesis_event["hash"]
        )

        self.chain.append(link_event)
        self.state["identity_graph"][root_identity]["linked_wallets"].append(treasury_id)

        return self.state


    def create_wallet(self, identity: str, wallet_id: str):
        """Bind wallet to identity in event graph"""

        event = create_event(
            "CREATE_WALLET",
            {
                "identity": identity,
                "wallet": wallet_id
            },
            prev_hash=self.chain[-1]["hash"] if self.chain else "GENESIS"
        )

        self.chain.append(event)

        self.state["accounts"].setdefault(wallet_id, Decimal("0"))
        self.state["identity_graph"].setdefault(identity, {
            "node_type": "USER_IDENTITY",
            "linked_wallets": []
        })

        self.state["identity_graph"][identity]["linked_wallets"].append(wallet_id)

        return event


    def transfer(self, from_wallet: str, to_wallet: str, amount: str):
        """Event-sourced transfer (append-only)"""

        amt = Decimal(amount)

        event = create_event(
            "TRANSFER",
            {
                "from": from_wallet,
                "to": to_wallet,
                "amount": str(amt),
            },
            prev_hash=self.chain[-1]["hash"] if self.chain else "GENESIS"
        )

        self.chain.append(event)

        self.state["accounts"][from_wallet] = self.state["accounts"].get(from_wallet, Decimal("0")) - amt
        self.state["accounts"][to_wallet] = self.state["accounts"].get(to_wallet, Decimal("0")) + amt

        return event


    def snapshot(self):
        """Immutable snapshot of truth state"""

        return {
            "snapshot_id": str(uuid.uuid4()),
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "accounts": {k: str(v) for k, v in self.state["accounts"].items()},
            "identity_graph": self.state["identity_graph"],
            "chain_length": len(self.chain),
        }


# ---------------------------
# BOOTSTRAP ENTRY
# ---------------------------

def run():
    engine = GenesisEngine()

    engine.bootstrap_genesis(
        root_identity="THOMAS_LEE_HARVEY",
        initial_supply="56000000000"
    )

    # Example wallet bindings (you will expand later)
    engine.create_wallet("THOMAS_LEE_HARVEY", "THOMAS_LH")
    engine.create_wallet("THOMAS_LEE_HARVEY", "OMEGA_CREDIT")
    engine.create_wallet("THOMAS_LEE_HARVEY", "OMEGA_RESERVE")
    engine.create_wallet("THOMAS_LEE_HARVEY", "OMEGA_INVESTMENT")

    engine.transfer("OMEGA_TREASURY", "OMEGA_CREDIT", "1000")

    snap = engine.snapshot()

    print("🔱 OMEGA GENESIS EVENT ENGINE")
    print(json.dumps(snap, indent=2, cls=DecimalEncoder))


if __name__ == "__main__":
    run()

