import os

class OmegaConfig:
    """
    Zero-trust config access layer
    """

    @staticmethod
    def require(key: str):
        value = os.getenv(key)

        if value is None or value == "":
            raise RuntimeError(f"CONFIG MISSING: {key}")

        return value

    @staticmethod
    def optional(key: str, default=None):
        return os.getenv(key, default)
