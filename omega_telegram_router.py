from omega_control_plane_api import (
    balance_handler,
    transfer_funds,
    create_card,
    history
)

# ---------------------------
# COMMAND ROUTER
# ---------------------------
def handle_command(cmd, user_id, payload=None):

    if cmd == "balance":
        return balance_handler(user_id)

    if cmd == "transfer":
        recipient, amount = payload
        return transfer_funds(user_id, recipient, amount)

    if cmd == "card":
        return create_card(user_id)

    if cmd == "history":
        return history(user_id)

    return {"error": "UNKNOWN_COMMAND"}
