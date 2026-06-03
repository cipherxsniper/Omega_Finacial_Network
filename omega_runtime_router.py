from omega_spend_gate import spend_treasury
from omega_ledger_read_engine import get_balance, get_history
from omega_treasury_card_engine import issue_treasury_card

# 🔱 SINGLE GLOBAL FINANCIAL ROUTER

def balance(account_id=None):
    return get_balance(account_id)

def history(account_id=None):
    return get_history(account_id)

def transfer(sender, recipient, amount):
    return spend_treasury(
        event_id=f"evt_{sender}_{recipient}",
        amount=amount,
        recipient_account=recipient,
        secret="OMEGA_SECRET"
    )

def card_issue():
    return issue_treasury_card()
