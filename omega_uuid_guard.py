import uuid

def ensure_uuid(v):
    if isinstance(v, uuid.UUID):
        return v
    return uuid.UUID(str(v))
