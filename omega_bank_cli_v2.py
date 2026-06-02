#!/usr/bin/env python3
import argparse
import sys
from decimal import Decimal
from omega_money_router import router

def main():
    parser = argparse.ArgumentParser(description="Omega Bank CLI v2 (Wired to Money Router)")
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Balance
    p_balance = subparsers.add_parser("balance")
    p_balance.add_argument("wallet_id")
    
    # Send
    p_send = subparsers.add_parser("send")
    p_send.add_argument("sender")
    p_send.add_argument("receiver")
    p_send.add_argument("amount", type=Decimal)

    # Accounts
    p_accounts = subparsers.add_parser("accounts")

    # Audit
    p_audit = subparsers.add_parser("audit")

    # Freeze/Unfreeze
    p_freeze = subparsers.add_parser("freeze")
    p_freeze.add_argument("wallet_id")

    p_unfreeze = subparsers.add_parser("unfreeze")
    p_unfreeze.add_argument("wallet_id")

    args = parser.parse_args()

    if args.command == "balance":
        balance = router.get_balance(args.wallet_id)
        print(f"Balance for {args.wallet_id}: {balance}")
    
    elif args.command == "send":
        result = router.send_money(args.sender, args.receiver, args.amount)
        if result['success']:
            print(f"Success! TXID: {result['tx_id']}")
        else:
            print(f"Error: {result['error']}")

    elif args.command == "accounts":
        accounts = router.list_accounts()
        for acc in accounts:
            status = "FROZEN" if acc['is_frozen'] else "ACTIVE"
            print(f"{acc['wallet_id']} | {acc['owner_name']} | {status}")

    elif args.command == "audit":
        audit = router.run_audit()
        print(f"Audit Result: {'PASSED' if audit['integrity'] else 'FAILED'}")
        print(f"Total Volume: {audit['total_volume']}")

    elif args.command == "freeze":
        router.set_freeze_status(args.wallet_id, True)
        print(f"Wallet {args.wallet_id} FROZEN.")

    elif args.command == "unfreeze":
        router.set_freeze_status(args.wallet_id, False)
        print(f"Wallet {args.wallet_id} UNFROZEN.")

if __name__ == "__main__":
    main()
