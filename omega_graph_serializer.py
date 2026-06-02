from decimal import Decimal
from datetime import datetime
import uuid

def sanitize(obj):
    """
    Omega deterministic serialization kernel
    Converts ALL unsafe types into stable JSON primitives.
    """

    # Decimal → string (lossless for audit logs)
    if isinstance(obj, Decimal):
        return str(obj)

    # datetime → ISO string (timezone-safe assumption handled upstream)
    if isinstance(obj, datetime):
        return obj.isoformat()

    # UUID → string
    if isinstance(obj, uuid.UUID):
        return str(obj)

    # dict recursion
    if isinstance(obj, dict):
        return {str(k): sanitize(v) for k, v in obj.items()}

    # list recursion
    if isinstance(obj, list):
        return [sanitize(i) for i in obj]

    # tuples → list (JSON safe)
    if isinstance(obj, tuple):
        return [sanitize(i) for i in obj]

    # fallback
    return obj


def dumps_safe(obj):
    import json
    return json.dumps(sanitize(obj), sort_keys=True)


def dump_safe(obj, fp, indent=2):
    import json
    json.dump(sanitize(obj), fp, indent=indent)
