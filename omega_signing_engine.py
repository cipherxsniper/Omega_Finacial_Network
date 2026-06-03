import hashlib
import json

def sign_transaction(tx, secret):
    canonical = json.dumps(tx, sort_keys=True).encode()
    return hashlib.sha256(canonical + secret.encode()).hexdigest()
