import sys
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# === OMEGA CI COMPATIBILITY EXPORT (DO NOT REMOVE) ===
import asyncio

async def run_ci_and_git_automation():
    """Wrapper for CI + git automation loop"""
    try:
        from ci.run_omega_ci import main as ci_main
    except Exception:
        ci_main = None

    while True:
        try:
            if ci_main:
                ci_main()
        except Exception as e:
            print("CI LOOP ERROR:", str(e))

        await asyncio.sleep(300)
