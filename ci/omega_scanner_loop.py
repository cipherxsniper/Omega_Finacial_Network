import asyncio
import os
import time
import subprocess
from datetime import datetime

from omega_safe_logger import get_logger

logger = get_logger(__name__)

GITHUB_REPO_URL = "https://github.com/cipherxsniper/omega-fintech"

async def run_ci_and_git_automation():
    logger.info("Starting background CI and Git automation loop.")

    while True:
        await asyncio.sleep(300)
        logger.info("Scanning for changes and running CI...")

        try:
            ci_result = subprocess.run(
                ["python3", os.path.join(os.path.dirname(__file__), "run_omega_ci.py")],
                capture_output=True,
                text=True,
                check=True
            )

            logger.info(ci_result.stdout)

            if "CI PASSED" in ci_result.stdout or "Omega CI checks passed" in ci_result.stdout:
                logger.info("CI passed. Simulating git automation.")

                ts = datetime.now().strftime("%Y%m%d%H%M%S")
                tag = f"omega-auto-milestone-{ts}"

                logger.info(f"Repo: {GITHUB_REPO_URL}")
                logger.info(f"Tag: {tag}")

            else:
                logger.warning("CI failed. Blocking automation.")

        except subprocess.CalledProcessError as e:
            logger.error(f"CI failed: {e.stderr}")
        except Exception as e:
            logger.error(f"CI loop error: {e}")
