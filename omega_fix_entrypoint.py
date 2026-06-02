import re

file_path = "omega_ceo_telegram.py"

with open(file_path, "r") as f:
    lines = f.readlines()

clean = []
skip_main_block = False
skip_router_block = False

for line in lines:

    # remove broken duplicate main definitions
    if re.match(r"^def main\(\):", line):
        skip_main_block = True
        continue

    # stop skipping main block when next def starts
    if skip_main_block and line.startswith("def ") and "main" not in line:
        skip_main_block = False

    if skip_main_block:
        continue

    # remove duplicate callback_router redefinition
    if re.match(r"^async def callback_router", line):
        skip_router_block = True
        continue

    if skip_router_block and line.startswith("async def ") and "callback_router" not in line:
        skip_router_block = False

    if skip_router_block:
        continue

    clean.append(line)

# append safe entrypoint
clean.append("\n\n# === AUTO RESTORED ENTRYPOINT ===\n")
clean.append("def main():\n")
clean.append("    print('[OMEGA] ENTRYPOINT RESTORED')\n")
clean.append("    from telegram.ext import Application\n")
clean.append("    import asyncio\n")
clean.append("    asyncio.run(_start())\n\n")

clean.append("async def _start():\n")
clean.append("    if not BOT_TOKEN:\n")
clean.append("        print('[OMEGA] Missing BOT_TOKEN')\n")
clean.append("        return\n")
clean.append("    app = Application.builder().token(BOT_TOKEN).build()\n")
clean.append("    app.add_handler(CommandHandler('start', cmd_start))\n")
clean.append("    app.add_handler(CommandHandler('accounts', cmd_accounts))\n")
clean.append("    app.add_handler(CommandHandler('balances', cmd_balances))\n")
clean.append("    app.add_handler(CommandHandler('ledger', cmd_ledger))\n")
clean.append("    app.add_handler(CommandHandler('snapshot', cmd_snapshot))\n")
clean.append("    app.add_handler(CommandHandler('transfer', cmd_transfer))\n")
clean.append("    app.add_handler(CommandHandler('approve', cmd_approve))\n")
clean.append("    app.add_handler(CommandHandler('reject', cmd_reject))\n")
clean.append("    app.add_handler(CommandHandler('approvals', cmd_approvals))\n")
clean.append("    app.add_handler(CommandHandler('status', cmd_status))\n")
clean.append("    app.add_handler(CallbackQueryHandler(callback_router))\n")
clean.append("    print('[OMEGA] BOT ONLINE')\n")
clean.append("    app.run_polling(drop_pending_updates=True)\n\n")

clean.append("if __name__ == '__main__':\n")
clean.append("    main()\n")

with open(file_path, "w") as f:
    f.writelines(clean)

print("[OMEGA] FIX APPLIED")
