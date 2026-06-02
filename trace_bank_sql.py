#!/usr/bin/env python3

import re

TARGET="omega_bank_shell.py"

with open(TARGET,"r",errors="ignore") as f:
    data=f.read()

for m in re.finditer(r"SELECT.*?;", data, re.S | re.I):
    print("\n" + "="*80)
    print(m.group(0))
    print("="*80)

