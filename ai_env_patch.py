# === OMEGA ENV SAFE PATCH (DROP-IN) ===
import os
from dotenv import load_dotenv

load_dotenv()

def get_env(key, default=None):
    return (
        os.getenv(key)
        or os.environ.get(key)
        or default
    )
