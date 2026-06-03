from omega_control_plane_api import get_balance, transfer_funds
from omega_card_acquiring_engine import issue_card

def balance(update, context):
    update.message.reply_text(str(get_balance()))

def transfer(update, context):
    update.message.reply_text("TRANSFER MODE ACTIVE")

def history(update, context):
    update.message.reply_text("[]")

def card(update, context):
    update.message.reply_text(str(issue_card("TREASURY")))
