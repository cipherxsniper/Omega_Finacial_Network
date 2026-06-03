from omega_v4_certification_harness import certify

def publish(event):
    event = certify(event)
    return event
