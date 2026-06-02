from uuid import uuid4

async def account_create(update, context):
    if not context.args or len(context.args) < 2:
        await update.message.reply_text(
            "Usage:\n/account_create <name> <type>\nExample:\n/account_create treasury wallet"
        )
        return

    name = context.args[0]
    acc_type = context.args[1]

    conn = context.bot_data["db"]()
    cur = conn.cursor()

    cur.execute(
        "INSERT INTO accounts (id, name, type) VALUES (%s, %s, %s)",
        (str(uuid4()), name, acc_type),
    )

    conn.commit()
    cur.close()
    conn.close()

    await update.message.reply_text("ACCOUNT CREATED ✔")
