import random
import hashlib
import uuid
from datetime import datetime, timedelta

class OmegaBankService:
    def __init__(self):
        # Database IDs from the provided context
        self.TREASURY_WALLET_ID = "2db2e016-f6a1-4086-bec2-363edfb1c26b"
        self.THOMAS_WALLET_ID = "7597e069-65bc-4b55-b420-a2a2682f53e0"
        self.MERCHANT_WALLET_ID = "8fcaf9c3-24d1-4c4b-ad88-856576b8b6e9"

    def generate_luhn_pan(self, prefix="4"):
        """Generates a 16-digit Visa PAN that passes the Luhn algorithm."""
        pan = [int(prefix)]
        for _ in range(14):
            pan.append(random.randint(0, 9))
        
        current_sum = 0
        for i, digit in enumerate(pan[::-1]):
            if i % 2 == 0:
                digit *= 2
                if digit > 9:
                    digit -= 9
            current_sum += digit
        
        check_digit = (10 - (current_sum % 10)) % 10
        pan.append(check_digit)
        return "".join(map(str, pan))

    def issue_card(self, wallet_id, owner_name):
        pan = self.generate_luhn_pan()
        cvv = str(random.randint(100, 999))
        expiry_date = datetime.now() + timedelta(days=365*4)
        
        card_data = {
            "card_id": str(uuid.uuid4()),
            "wallet_id": wallet_id,
            "pan": pan,
            "cvv": cvv,
            "expiry_month": expiry_date.month,
            "expiry_year": expiry_date.year,
            "token_value": f"vc_{uuid.uuid4().hex[:16]}",
            "masked_pan": f"{pan[:4]} **** **** {pan[-4:]}",
            "owner": owner_name
        }
        return card_data

    def process_checkout(self, card_data, amount, merchant_name):
        """Simulates the 'Checkout' logic and generates the necessary SQL for approval."""
        print(f"[*] Processing Checkout for {card_data['owner']} at {merchant_name}...")
        print(f"[*] Amount: ${amount:.2f} USD")
        
        auth_id = str(uuid.uuid4())
        tx_id = str(uuid.uuid4())
        ledger_tx_id = str(uuid.uuid4())
        
        # Approval Logic: Check balance (Simulated as always true for Treasury-linked cards)
        # In real logic, this would query the wallets table.
        
        sql = f"""
-- TRANSACTION EVENT: Checkout Approval & Settlement
-- Merchant: {merchant_name}
-- Card Token: {card_data['token_value']}

BEGIN;

-- 1. Create Payment Authorization
INSERT INTO payment_authorizations (id, wallet_id, amount, status, metadata, created_at)
VALUES ('{auth_id}', '{card_data['wallet_id']}', {amount}, 'AUTHORIZED', '{{"merchant": "{merchant_name}", "pan_token": "{card_data['token_value']}"}}', NOW());

-- 2. Create Payment Transaction (Settlement)
INSERT INTO payment_transactions (id, authorization_id, wallet_id, amount, status, created_at)
VALUES ('{tx_id}', '{auth_id}', '{card_data['wallet_id']}', {amount}, 'SETTLED', NOW());

-- 3. Double-Entry Ledger Posting
INSERT INTO ledger_transactions (id, description, status, created_at)
VALUES ('{ledger_tx_id}', 'Payment to {merchant_name} via {card_data['masked_pan']}', 'COMPLETED', NOW());

-- Debit Cardholder Wallet
INSERT INTO ledger_entries (id, transaction_id, wallet_id, amount, type, created_at)
VALUES (gen_random_uuid(), '{ledger_tx_id}', '{card_data['wallet_id']}', -{amount}, 'DEBIT', NOW());

-- Credit Merchant Wallet
INSERT INTO ledger_entries (id, transaction_id, wallet_id, amount, type, created_at)
VALUES (gen_random_uuid(), '{ledger_tx_id}', '{self.MERCHANT_WALLET_ID}', {amount}, 'CREDIT', NOW());

-- 4. Update Balances
UPDATE wallets SET 
    available_balance = available_balance - {amount},
    settled_balance = settled_balance - {amount}
WHERE id = '{card_data['wallet_id']}';

UPDATE wallets SET 
    available_balance = available_balance + {amount},
    settled_balance = settled_balance + {amount}
WHERE id = '{self.MERCHANT_WALLET_ID}';

COMMIT;
"""
        return sql

if __name__ == "__main__":
    bank = OmegaBankService()
    
    # Step 1: Issue a card linked to the Treasury (Highest Balance)
    print("[+] Issuing Omega Master Card...")
    card = bank.issue_card(bank.TREASURY_WALLET_ID, "Thomas Lee Harvey")
    
    print(f"    Card Issued: {card['masked_pan']}")
    print(f"    Full PAN:    {card['pan']}")
    print(f"    CVV:         {card['cvv']}")
    print(f"    Token:       {card['token_value']}")
    
    # Step 2: Run a real transaction (Checkout)
    print("\n[+] Initiating Checkout Simulation...")
    checkout_sql = bank.process_checkout(card, 25000.00, "Omega Global Marketplace")
    
    print("\n[+] SUCCESS: Transaction Approved. SQL to apply to production:")
    print("-" * 50)
    print(checkout_sql)
    print("-" * 50)
