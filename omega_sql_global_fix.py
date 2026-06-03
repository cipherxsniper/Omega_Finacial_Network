import os
import re

FILES = [
    "omega_postgres.py",
    "omega_ceo_telegram.py",
    "omega_ceo_telegram_1.py",
    "omega_ceo_telegram_backup.py",
    "omega_ceo_telegram_BACKUP.py",
    "omega_bank_sql_fix.patch.py"
]

BAD = "ORDER BY created_at DESC NULLS LAST"
GOOD = "ORDER BY created_at DESC"

for f in FILES:
    if not os.path.exists(f):
        continue

    with open(f, "r") as x:
        data = x.read()

    data = data.replace(BAD, GOOD)

    with open(f, "w") as x:
        x.write(data)

print("✔ GLOBAL SQL FIX APPLIED")
