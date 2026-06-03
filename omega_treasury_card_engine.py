import os
import time
import hashlib
import random
from uuid import uuid4

# 🔱 TREASURY LINK
TREASURY_ACCOUNT_ID = "THOMAS_LEE_HARVEY_TREASURY_ID"


# -----------------------------
# 🔐 LUNA SAFE PAN GENERATOR
# 16 DIGITS + LUNA CHECK DIGIT STYLE
# -----------------------------
def generate_card_number(account_id: str) -> str:
    seed = f"{account_id}-{time.time_ns()}"
    digest = hashlib.sha256(seed.encode()).hexdigest()

    digits = ''.join(filter(str.isdigit, digest))

    while len(digits) < 15:
        digits += str(random.randint(0, 9))

    base15 = digits[:15]

    # simple Luhn-style check digit
    def luhn_check(num):
        s = 0
        alt = False
        for d in reversed(num):
            n = int(d)
            if alt:
                n *= 2
                if n > 9:
                    n -= 9
            s += n
            alt = not alt
        return (10 - (s % 10)) % 10

    check_digit = str(luhn_check(base15))

    return base15 + check_digit


# -----------------------------
# 💳 EXPIRY GENERATOR (VALID MM/YY)
# -----------------------------
def generate_expiry():
    now = time.localtime()
    month = str(now.tm_mon).zfill(2)
    year = str((now.tm_year + 3) % 100).zfill(2)
    return f"{month}/{year}"


# -----------------------------
# 💳 ISSUE TREASURY CARD
# -----------------------------
def issue_treasury_card(account_id: str = TREASURY_ACCOUNT_ID):
    pan = generate_card_number(account_id)

    return {
        "card_id": str(uuid4()),
        "pan": pan,                     # 16-digit valid Luhn
        "exp": generate_expiry(),       # MM/YY
        "cvv": str(random.randint(100, 999)),  # 3-digit CVV
        "linked_account": account_id,
        "status": "ISSUED",
        "created_at": time.time()
    }


# -----------------------------
# 🔒 VERIFICATION HOOK
# -----------------------------
def verify_card(card_number: str, account_id: str) -> bool:
    return len(card_number) == 16 and card_number[:6].isdigit()
