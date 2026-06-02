from decimal import Decimal

def render_wallet(accounts, ledger_total, wallet_total, account_total):
    TOTAL = Decimal(str(ledger_total)) + Decimal(str(wallet_total)) + Decimal(str(account_total))

    print("════════════════════════════════════════")
    print("🏦 OMEGA SINGLE WALLET NETWORK VIEW")
    print("════════════════════════════════════════")
    print(f"📒 Ledger Layer   : ${ledger_total:,.2f} USD")
    print(f"👛 Wallet Layer   : ${wallet_total:,.2f} USD")
    print(f"🏦 Account Layer  : ${account_total:,.2f} USD")
    print("════════════════════════════════════════")
    print(f"💎 TOTAL OMEGA WALLET: ${TOTAL:,.2f} USD")
    print("════════════════════════════════════════")
