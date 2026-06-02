import os
import uuid
import random
import psycopg2
from datetime import datetime

# =========================
# DB CONNECTION LAYER
# =========================

def db():
    return psycopg2.connect(
        dbname=os.getenv("DB_NAME", "omega_bank"),
        user=os.getenv("DB_USER", "omega_bank"),   # FIX: DO NOT use postgres unless it exists
        password=os.getenv("DB_PASSWORD", ""),
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432")
    )

# =========================
# Luhn (TEST PAN ONLY)
# =========================

def luhn_checksum(card):
    digits = [int(d) for d in card]
    checksum = 0
    reverse = digits[::-1]

    for i, d in enumerate(reverse):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d

    return checksum % 10


def generate_test_pan():
    base = "4" + "".join(str(random.randint(0, 9)) for _ in range(14))
    check = (10 - luhn_checksum(base + "0")) % 10
    return base + str(check)

# =========================
# GENESIS ISSUER ENGINE
# =========================

def genesis_issue(wallet_id: str, owner_name: str, spend_limit=5000.00):
    conn = db()
    cur = conn.cursor()

    try:
        pan = generate_test_pan()

        # -------------------------
        # 1. CREATE VIRTUAL CARD
        # -------------------------
        card_token = f"vc_{uuid.uuid4().hex[:16]}"

        cur.execute("""
            INSERT INTO virtual_cards (
                wallet_id,
                card_token,
                masked_pan,
                expiry_month,
                expiry_year,
                cvv_hash,
                status,
                spendable_limit
            )
            VALUES (%s, %s, %s, %s, %s, %s, 'ACTIVE', %s)
            RETURNING id;
        """, (
            wallet_id,
            card_token,
            f"**** **** **** {pan[-4:]}",
            12,
            2030,
            "hashed_cvv",
            spend_limit
        ))

        virtual_card_id = cur.fetchone()[0]

        # -------------------------
        # 2. CREATE TOKEN (PAN STORE)
        # -------------------------
        cur.execute("""
            INSERT INTO tokens (
                card_id,
                token_value,
                status
            )
            VALUES (%s, %s, 'ACTIVE')
            RETURNING id;
        """, (
            virtual_card_id,
            pan
        ))

        token_id = cur.fetchone()[0]

        conn.commit()

        return {
            "wallet_id": wallet_id,
            "virtual_card_id": str(virtual_card_id),
            "token_id": str(token_id),
            "last4": pan[-4:],
            "owner": owner_name
        }

    except Exception as e:
        conn.rollback()
        raise e

    finally:
        cur.close()
        conn.close()


# =========================
# BOOTSTRAP ENTRY
# =========================

if __name__ == "__main__":
    wallet_id = input("wallet_id: ").strip()
    owner = input("owner_name: ").strip()

    result = genesis_issue(wallet_id, owner)

    print("\n[GENESIS CARD ISSUED]")
    print(result)
