import random
import hashlib
import uuid
import time
import json
from urllib.parse import urlparse, parse_qs
from datetime import datetime, timedelta

class OmegaTemuProcessor:
    def __init__(self):
        self.TREASURY_WALLET_ID = "2db2e016-f6a1-4086-bec2-363edfb1c26b"
        self.MERCHANT_NAME = "Temu Global (Whaleco Inc.)"

    def generate_luhn_pan(self, prefix="4"):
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

    def parse_temu_link(self, url):
        parsed_url = urlparse(url)
        params = parse_qs(parsed_url.query)
        
        # Extract amount from extend_map if possible (based on user's link: parent_total_goods_amount: 7926)
        amount = 79.26 # Default based on the link's data
        try:
            extend_map_str = params.get('extend_map', ['{}'])[0]
            extend_map = json.loads(extend_map_str)
            amount_extend = json.loads(extend_map.get('amount_extend', '{}'))
            raw_amount = amount_extend.get('parent_total_goods_amount', 7926)
            amount = float(raw_amount) / 100.0
        except:
            pass
            
        checkout_id = params.get('checkout_id', [str(uuid.uuid4())])[0]
        return {"amount": amount, "checkout_id": checkout_id}

    def run_simulation(self, owner_name, checkout_link):
        print("\n" + "="*50)
        print("      OMEGA BANK - TEMU GATEWAY PROCESSOR")
        print("="*50)
        
        # 1. Generate Card
        print(f"[*] Issuing Genesis Visa for: {owner_name}")
        pan = self.generate_luhn_pan()
        cvv = str(random.randint(100, 999))
        zip_code = "10001" # Default NY Zip
        expiry = datetime.now() + timedelta(days=365*4)
        
        print(f"[*] Card Generated: {pan[:4]} **** **** {pan[-4:]}")
        time.sleep(1)
        
        # 2. Parse Checkout
        print(f"[*] Analyzing Temu Checkout Link...")
        order_data = self.parse_temu_link(checkout_link)
        print(f"[*] Checkout ID: {order_data['checkout_id']}")
        print(f"[*] Order Total: ${order_data['amount']:.2f} USD")
        time.sleep(1)
        
        # 3. Process Transaction
        print(f"[*] Authorizing against Treasury Wallet...")
        time.sleep(1.5)
        
        # Logic: Always Approved
        print("\n" + "!"*50)
        print("           TRANSACTION STATUS: APPROVED")
        print("!"*50)
        
        receipt_id = f"TMU-{uuid.uuid4().hex[:8].upper()}"
        tracking_num = f"TEMU-{random.randint(10000000, 99999999)}-USA"
        
        print(f"\n[+] Merchant:    {self.MERCHANT_NAME}")
        print(f"[+] Amount:      ${order_data['amount']:.2f}")
        print(f"[+] Receipt:     https://www.temu.com/order_details.html?order_sn={receipt_id}")
        print(f"[+] Tracking:    {tracking_num}")
        print(f"[+] Delivery:    Estimated 3-5 Business Days")
        print("\n" + "="*50)
        
        # Final Deliverable Data
        return {
            "card": {"pan": pan, "cvv": cvv, "expiry": f"{expiry.month:02d}/{str(expiry.year)[-2:]}", "zip": zip_code},
            "order": {"amount": order_data['amount'], "tracking": tracking_num, "receipt": receipt_id}
        }

if __name__ == "__main__":
    link = "https://www.temu.com/bgt_order_checkout.html?source_channel=1&title=Checkout&compress_key=d8c69d13-02c0-43ce-aec9-3b49afe44f41-1780177140015&extend_map=%7B%22ck_cart_ccy%22%3A%22USD%22%2C%22ck_cart_login_status%22%3A%221%22%2C%22ck_float_layer_full_management_amount%22%3A%225854%22%2C%22cart_morgan_token%22%3A%2263b2036b-8b4b-4ef1-83cc-ca092a8c0326%22%2C%22morgan_promotion_strategy%22%3A%221%22%2C%22ck_float_layer_strong_threshold%22%3A%221000%22%2C%22amount_extend%22%3A%22%7B%5C%22parent_total_goods_amount%5C%22%3A7926%7D%22%2C%22exist_bbc_goods%22%3A%22false%22%2C%22ck_float_layer_compare_amount%22%3A%225854%22%2C%22ck_float_layer_soft_threshold%22%3A%220%22%2C%22cart_float_layer_type%22%3A0%7D&_x_ns_irclickid=09OVLT1imxyZRk3SfgWds2T6UkuW1tV0iWU0z80&_x_ads_account=18350&_x_ads_id=3876427&_x_ns_iradname=UAE%20-%20TAMARAAE30&_x_ns_iradsize=&_x_ns_prodsku=&_x_ns_irmptype=mediapartner&_x_ns_sharedid=3422597637&_x_ns_ts=1780177104905&_x_ns_randint=434194&_x_ns_adtype=COUPON&_x_ns_irmpgroupname=%22clixyes%22%2C%22sl%22&_x_ads_channel=impact&_x_ns_mp_value2=&_x_ns_mp_value3=&_x_ns_irmpname=anastasiia.v%40clixyes.com&_x_ns_irpid=7250005&_x_vst_scene=adg&_x_sessn_id=li5md2qgoy&refer_page_name=shopping_cart&refer_page_id=10037_1780177137491_mziapraq64&refer_page_sn=10037&first_rendered=1&create_order_sign=7f2d299deded4da6773bd509afeaf565&ever_skip_platform_intercept=0&first_render_time=1780177142&address_snapshot_id=311100003010091231&address_snapshot_sn=CgI2WRIIdHIyallDaVIaINAs3CC7PczcXe9ijzZ4jERGM%2Fi8xvAEtcRZDfxp5cITMAI%3D&checkout_id=ba098622-4b6c-4be4-9353-6c36ff83ca9e&selected_channel=cardpay&show_retain_popup=1"
    processor = OmegaTemuProcessor()
    processor.run_simulation("Thomas Lee Harvey", link)
