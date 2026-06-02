from decimal import Decimal
from datetime import datetime, date


def sanitize(obj):
    """
    Omega Truth Graph deterministic serializer.

    Converts all non-JSON-native types into stable deterministic primitives.
    """

    # Decimal → string (critical for financial precision)
    if isinstance(obj, Decimal):
        return str(obj)

    # datetime → ISO string (FIX for your crash)
    if isinstance(obj, datetime):
        return obj.isoformat()

    # date → ISO string
    if isinstance(obj, date):
        return obj.isoformat()

    # dict recursion
    if isinstance(obj, dict):
        return {k: sanitize(v) for k, v in obj.items()}

    # list recursion
    if isinstance(obj, list):
        return [sanitize(i) for i in obj]

    # tuples → list (json-safe)
    if isinstance(obj, tuple):
        return [sanitize(i) for i in obj]

    return obj
