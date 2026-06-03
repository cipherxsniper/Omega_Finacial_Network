import os
from cryptography.fernet import Fernet

class SecureEnv:
    """
    Encrypted .env support (optional enterprise mode)
    """

    def __init__(self, key: str = None):
        self.key = key or os.getenv("OMEGA_ENV_KEY")

    def decrypt(self, encrypted_value: str):
        if not self.key:
            raise ValueError("Missing encryption key")

        f = Fernet(self.key.encode())
        return f.decrypt(encrypted_value.encode()).decode()

def load_secure_env():
    """CI-safe compatibility wrapper"""
    return SecureEnv().load() if hasattr(SecureEnv, "load") else SecureEnv()

def load_secure_env():
    """CI-safe compatibility wrapper"""
    return SecureEnv().load() if hasattr(SecureEnv, "load") else SecureEnv()


    def get(self, key, default=None):
        try:
            data = self.load() if hasattr(self, "load") else self.__dict__
            return data.get(key, default) if isinstance(data, dict) else getattr(data, key, default)
        except Exception:
            return default
