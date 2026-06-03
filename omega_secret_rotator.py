import os
import time
import hashlib
from typing import Dict

class SecretRotator:
    """
    Handles runtime secret versioning (NOT stored in repo)
    """

    def __init__(self):
        self.cache: Dict[str, str] = {}
        self.last_rotation = {}

    def load(self, key: str):
        value = os.getenv(key)

        if not value:
            raise ValueError(f"Missing env key: {key}")

        return value

    def rotate_key(self, key: str):
        """
        Simulated rotation trigger (hook into Stripe/GitHub/Telegram later)
        """
        new_version = hashlib.sha256(
            f"{key}-{time.time()}".encode()
        ).hexdigest()

        self.last_rotation[key] = new_version
        return new_version

    def get(self, key: str):
        if key not in self.cache:
            self.cache[key] = self.load(key)
        return self.cache[key]
