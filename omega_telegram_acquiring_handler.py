from omega_card_swipe_engine import swipe_card
from omega_settlement_engine import authorize, capture

async def handle_buy(update, context):
    """
    /buy AMAZON 500
    """

    parts = update.message.text.split()
    merchant = parts[1]
    amount = float(parts[2])

    card = context.user_data.get("card")

    result = swipe_card(card, merchant, amount)

    await update.message.reply_text(f"🧾 PAYMENT RESULT: {result}")


async def handle_settle(update, context):
    """
    /settle <intent_id>
    """

    intent_id = update.message.text.split()[1]

    result = capture(intent_id)

    await update.message.reply_text(f"💰 SETTLEMENT: {result}")
