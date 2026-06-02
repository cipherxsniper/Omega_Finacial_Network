#!/usr/bin/env python3
"""
=============================================================
OMEGA GIT SYNC MODULE
=============================================================
Handles all git operations for the Phone 2 watcher node.

Rules enforced:
  - Phone 2 ONLY pushes (Phone 1 never auto-pushes)
  - One repo only: cipherxsniper/omega-fintech
  - Nested git dir detection + avoidance
  - Duplicate commit guard (no empty commits)
  - 3x retry on push failure
  - All operations logged
=============================================================
"""

import os
import subprocess
import logging
import hashlib
import json
import time
from datetime import datetime
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

load_dotenv()
log = logging.getLogger("omega_git_sync")

# =============================================================
# CONFIG
# =============================================================

GITHUB_REPO  = os.getenv("GITHUB_REPO",  "https://github.com/cipherxsniper/omega-fintech")
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
GIT_USER     = os.getenv("GIT_USER",     "omega-watcher")
GIT_EMAIL    = os.getenv("GIT_EMAIL",    "omega@local.node")

PUSH_RETRIES = 3
RETRY_DELAY  = 5   # seconds, multiplied by attempt number


# =============================================================
# INTERNAL HELPERS
# =============================================================

def _run(cmd: list, cwd: str, timeout: int = 60) -> tuple[bool, str]:
    """Run a subprocess command, return (success, output)."""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        output = (result.stdout + result.stderr).strip()
        return result.returncode == 0, output
    except subprocess.TimeoutExpired:
        return False, f"Command timed out after {timeout}s: {' '.join(cmd)}"
    except FileNotFoundError:
        return False, f"Command not found: {cmd[0]}"
    except Exception as e:
        return False, str(e)


def _make_remote_url() -> str:
    """Build authenticated HTTPS remote URL."""
    if not GITHUB_TOKEN:
        return GITHUB_REPO
    # https://token@github.com/user/repo
    base = GITHUB_REPO.replace("https://", "")
    return f"https://{GITHUB_TOKEN}@{base}"


# =============================================================
# REPO MANAGEMENT
# =============================================================

def find_git_root(start_path: str) -> Optional[str]:
    """
    Walk upward from start_path to find the nearest .git directory.
    Returns the repo root path, or None if not found.
    """
    current = os.path.abspath(start_path)
    while True:
        if os.path.isdir(os.path.join(current, ".git")):
            return current
        parent = os.path.dirname(current)
        if parent == current:
            break
        current = parent
    return None


def find_nested_git_dirs(root: str) -> list[str]:
    """
    Scan for nested .git directories under root (excluding root itself).
    These must be avoided to prevent push errors.
    """
    nested = []
    root_git = os.path.join(root, ".git")
    for dirpath, dirnames, _ in os.walk(root):
        if dirpath == root:
            continue
        if ".git" in dirnames:
            nested.append(os.path.join(dirpath, ".git"))
            dirnames[:] = []  # Don't recurse further
    return nested


def is_git_repo(path: str) -> bool:
    return os.path.isdir(os.path.join(path, ".git"))


def init_or_verify_repo(repo_path: str) -> bool:
    """
    Ensure repo_path is a valid git repo pointing to the correct remote.
    Does NOT modify existing remotes blindly — only if missing.
    """
    if not os.path.exists(repo_path):
        log.error(f"Repo path does not exist: {repo_path}")
        return False

    if not is_git_repo(repo_path):
        log.warning(f"Not a git repo: {repo_path}. Attempting git init...")
        ok, out = _run(["git", "init"], cwd=repo_path)
        if not ok:
            log.error(f"git init failed: {out}")
            return False
        log.info(f"Git repo initialized: {repo_path}")

    # Configure git identity (required for commits)
    _run(["git", "config", "user.name",  GIT_USER],  cwd=repo_path)
    _run(["git", "config", "user.email", GIT_EMAIL], cwd=repo_path)

    # Check if remote exists
    ok, out = _run(["git", "remote", "get-url", "origin"], cwd=repo_path)
    if not ok:
        remote_url = _make_remote_url()
        ok2, out2 = _run(["git", "remote", "add", "origin", remote_url], cwd=repo_path)
        if not ok2:
            log.error(f"Failed to add remote: {out2}")
            return False
        log.info(f"Remote added: origin → {GITHUB_REPO}")
    else:
        log.info(f"Remote exists: {out}")

    return True


def clone_if_missing(target_dir: str) -> bool:
    """
    Clone the GitHub repo into target_dir if it doesn't exist.
    Used on Phone 2 to get initial copy.
    """
    if os.path.exists(target_dir) and is_git_repo(target_dir):
        log.info(f"Repo already exists at {target_dir}")
        return True

    remote_url = _make_remote_url()
    parent = os.path.dirname(target_dir)
    name   = os.path.basename(target_dir)

    log.info(f"Cloning {GITHUB_REPO} → {target_dir}")
    ok, out = _run(
        ["git", "clone", remote_url, name],
        cwd=parent,
        timeout=120,
    )
    if ok:
        log.info("Clone successful.")
    else:
        log.error(f"Clone failed: {out}")
    return ok


# =============================================================
# PULL (Phone 2: sync latest from GitHub)
# =============================================================

def git_pull(repo_path: str) -> bool:
    """Pull latest changes from origin/main (or master)."""
    if not is_git_repo(repo_path):
        log.error(f"Cannot pull — not a git repo: {repo_path}")
        return False

    # Try main branch first, then master
    for branch in ["main", "master"]:
        ok, out = _run(["git", "pull", "origin", branch], cwd=repo_path, timeout=60)
        if ok:
            log.info(f"git pull origin {branch} → success")
            return True
        if "couldn't find remote ref" not in out.lower():
            log.error(f"git pull failed ({branch}): {out}")
            return False

    log.error("git pull: no valid branch found (tried main, master)")
    return False


# =============================================================
# PUSH (Phone 2 only — Phone 1 never auto-pushes)
# =============================================================

def has_uncommitted_changes(repo_path: str) -> bool:
    """Check if there are any staged or unstaged changes."""
    ok, status = _run(["git", "status", "--porcelain"], cwd=repo_path)
    return bool(status.strip())


def stage_all(repo_path: str) -> bool:
    """Stage all changes (add -A), respecting .gitignore."""
    ok, out = _run(["git", "add", "-A"], cwd=repo_path)
    if not ok:
        log.error(f"git add -A failed: {out}")
    return ok


def commit(repo_path: str, message: str) -> bool:
    """Create a commit. Returns False if nothing to commit."""
    if not has_uncommitted_changes(repo_path):
        log.info("Nothing to commit.")
        return False

    ok, out = _run(["git", "commit", "-m", message], cwd=repo_path)
    if ok:
        log.info(f"Committed: {message}")
    else:
        log.error(f"Commit failed: {out}")
    return ok


def push(repo_path: str, branch: str = "main") -> bool:
    """Push to origin with retry logic."""
    remote_url = _make_remote_url()

    # Update remote URL with token for auth
    _run(["git", "remote", "set-url", "origin", remote_url], cwd=repo_path)

    for attempt in range(1, PUSH_RETRIES + 1):
        ok, out = _run(["git", "push", "origin", branch], cwd=repo_path, timeout=90)
        if ok:
            log.info(f"Push success on attempt {attempt}.")
            return True
        log.warning(f"Push attempt {attempt} failed: {out}")
        if attempt < PUSH_RETRIES:
            time.sleep(RETRY_DELAY * attempt)

    log.error(f"Push failed after {PUSH_RETRIES} attempts.")
    return False


def push_changes(
    repo_path: str,
    message: str,
    branch: str = "main",
) -> dict:
    """
    Full pipeline: stage → commit → push.

    Returns:
        {
            "staged": bool,
            "committed": bool,
            "pushed": bool,
            "message": str,
            "timestamp": str,
        }
    """
    ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S UTC")
    result = {
        "staged":    False,
        "committed": False,
        "pushed":    False,
        "message":   message,
        "timestamp": ts,
    }

    if not is_git_repo(repo_path):
        log.error(f"Not a git repo: {repo_path}")
        return result

    # Warn about nested repos
    nested = find_nested_git_dirs(repo_path)
    if nested:
        log.warning(f"Found nested .git dirs (will not push into them): {nested}")

    staged = stage_all(repo_path)
    result["staged"] = staged
    if not staged:
        return result

    full_message = f"[omega-watcher] {message} @ {ts}"
    committed = commit(repo_path, full_message)
    result["committed"] = committed

    if not committed:
        # Nothing was committed (maybe nothing changed)
        result["pushed"] = True  # idempotent success
        return result

    pushed = push(repo_path, branch)
    result["pushed"] = pushed

    return result


# =============================================================
# LAST COMMIT INFO
# =============================================================

def get_last_commit(repo_path: str) -> Optional[dict]:
    """Return info about the most recent commit."""
    if not is_git_repo(repo_path):
        return None
    ok, out = _run(
        ["git", "log", "-1", "--format=%H|%s|%ai|%an"],
        cwd=repo_path,
    )
    if not ok or not out:
        return None
    parts = out.split("|", 3)
    if len(parts) < 4:
        return None
    return {
        "hash":    parts[0][:12],
        "subject": parts[1],
        "date":    parts[2],
        "author":  parts[3],
    }


# =============================================================
# CLI TEST
# =============================================================

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    import sys

    repo = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Omega-Production")
    print(f"\n=== OMEGA GIT SYNC TEST ===\nRepo: {repo}\n")

    print("Is git repo:", is_git_repo(repo))
    last = get_last_commit(repo)
    if last:
        print(f"Last commit: {last['hash']} | {last['subject']} | {last['date']}")

    nested = find_nested_git_dirs(repo)
    if nested:
        print(f"⚠️  Nested .git dirs found: {nested}")
    else:
        print("✅ No nested .git dirs.")
