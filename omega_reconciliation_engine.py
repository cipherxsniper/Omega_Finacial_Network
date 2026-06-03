from omega_safety import safe

def reconcile(event):
    return {
        "status": "RECONCILED",
        "event": safe(event)
    }
