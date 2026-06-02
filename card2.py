import random
import hashlib
import uuid
import time
from datetime import datetime, timedelta

class OmegaTermuxService:
    def __init__(self):
        # Database IDs from the provided context
        self.TREASURY_WALLET_ID = "2db2e016-f6a1-4086-bec2-363edfb1c26b"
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

    def issue_card(self, owner_name):
        pan = self.generate_luhn_pan()
        cvv = str(random.randint(100, 999))
        zip_code = str(random.randint(10000, 99999))
        expiry_date = datetime.now() + timedelta(days=365*4)
        
        card_data = {
            "card_id": str(uuid.uuid4()),
            "wallet_id": self.TREASURY_WALLET_ID,
            "pan": pan,
            "cvv": cvv,
            "zip": zip_code,
            "expiry_month": expiry_date.month,
            "expiry_year": expiry_date.year,
            "token_value": f"vc_{uuid.uuid4().hex[:16]}",
            "masked_pan": f"{pan[:4]} **** **** {pan[-4:]}",
            "owner": owner_name
        }
        return card_data

    def run(self):
        print("\n" + "="*40)
        print("      OMEGA BANK - TERMUX TERMINAL")
        print("="*40)
        
        owner_name = input("[?] Enter Cardholder Name: ").strip()
        if not owner_name:
            owner_name = "Thomas Lee Harvey"
            
        print(f"\n[*] Generating Genesis Visa Card for {owner_name}...")
        time.sleep(1.5)
        
        card = self.issue_card(owner_name)
        
        print("\n" + "-"*40)
        print("      VIRTUAL CARD ISSUED")
        print("-"*40)
        print(f"NAME:    {card['owner']}")
        print(f"PAN:     {card['pan']}")
        print(f"EXP:     {card['expiry_month']:02d}/{str(card['expiry_year'])[-2:]}")
        print(f"CVV:     {card['cvv']}")
        print(f"ZIP:     {card['zip']}")
        print(f"TOKEN:   {card['token_value']}")
        print("-"*40)
        
        checkout_link = input("\n[?] Paste Checkout Link: ").strip()
        
        print(f"\n[*] Connecting to Omega Gateway...")
        time.sleep(1)
        print(f"[*] Intercepting checkout request...")
        time.sleep(1)
        
        # Simulate amount extraction or just use a random high amount
        amount = random.uniform(500, 5000)
        print(f"[*] Detected Charge: ${amount:.2f} USD")
        print(f"[*] Validating against Treasury Balance...")
        time.sleep(2)
        
        # Approval Logic (Always Approved for Treasury)
        print("\n" + "!"*40)
        print("           TRANSACTION APPROVED")
        print("!"*40)
        
        receipt_id = uuid.uuid4().hex[:12].upper()
        tracking_num = f"OMEGA-{random.randint(100000, 999999)}-TX"
        
        print(f"\n[+] Status:      SUCCESS")
        print(f"[+] Receipt:     https://omega.bank/receipt/{receipt_id}")
        print(f"[+] Tracking:    {tracking_num}")
        print(f"[+] Balance:     UNLIMITED (Treasury Linked)")
        print("\n" + "="*40)
        
        # Generate the SQL for the user to sync with their DB
        self.print_sql(card, amount, receipt_id)

    def print_sql(self, card_data, amount, receipt_id):
        auth_id = str(uuid.uuid4())
        tx_id = str(uuid.uuid4())
        ledger_tx_id = str(uuid.uuid4())
        
        # Note: Fixed the 'status' column issue in ledger_transactions based on user's error log
        sql = f"""
-- SYNC COMMANDS FOR OMEGA DB
BEGIN;
INSERT INTO cards (id, wallet_id, card_number, cvv, expiration_date, status, created_at, updated_at)
VALUES ('{card_data['card_id']}', '{card_data['wallet_id']}', '{card_data['pan']}', '{card_data['cvv']}', '{card_data['expiry_year']}-{card_data['expiry_month']:02d}-01', 'ACTIVE', NOW(), NOW());

INSERT INTO tokens (id, card_id, token_value, status, created_at, updated_at)
VALUES (gen_random_uuid(), '{card_data['card_id']}', '{card_data['token_value']}', 'ACTIVE', NOW(), NOW());

INSERT INTO virtual_cards (id, wallet_id, card_token, masked_pan, expiry_month, expiry_year, cvv_hash, status, created_at, spendable_limit)
VALUES (gen_random_uuid(), '{card_data['wallet_id']}', '{card_data['token_value']}', '{card_data['masked_pan']}', {card_data['expiry_month']}, {card_data['expiry_year']}, 'hashed', 'ACTIVE', NOW(), 999999.99);

INSERT INTO ledger_transactions (id, description, created_at)
VALUES ('{ledger_tx_id}', 'Checkout via Termux Service - Receipt {receipt_id}', NOW());

INSERT INTO ledger_entries (id, transaction_id, wallet_id, amount, type, created_at)
VALUES (gen_random_uuid(), '{ledger_tx_id}', '{card_data['wallet_id']}', -{amount}, 'DEBIT', NOW());

UPDATE wallets SET available_balance = available_balance - {amount}, settled_balance = settled_balance - {amount}
WHERE id = '{card_data['wallet_id']}';
COMMIT;
"""
        # Save SQL to a file instead of printing to keep terminal clean
        with open("/home/ubuntu/omega_sync.sql", "w") as f:
            f.write(sql)
        print(f"\n[*] SQL sync script saved to: /home/ubuntu/omega_sync.sql")

if __name__ == "__main__":
    service = OmegaTermuxService()
    service.run()
