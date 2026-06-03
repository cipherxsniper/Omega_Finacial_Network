import time

def safe_execute(fn, event):
    try:
        return fn(event)
    except Exception as e:
        print("[FATAL EVENT DROP]", str(e))
        time.sleep(0.1)
        return None
