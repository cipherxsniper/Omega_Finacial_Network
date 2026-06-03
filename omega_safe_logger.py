import re
import json

class SafeLogger:

    SENSITIVE_PATTERNS = [
        r"sk_live",
        r"api[_-]?key",
        r"token",
        r"secret",
        r"password"
    ]

    @staticmethod
    def sanitize(data):
        text = json.dumps(data, default=str)

        for p in SafeLogger.SENSITIVE_PATTERNS:
            text = re.sub(p, "[REDACTED]", text, flags=re.IGNORECASE)

        return text

    @staticmethod
    def log(event: dict):
        print("[OMEGA_LOG]", SafeLogger.sanitize(event))
