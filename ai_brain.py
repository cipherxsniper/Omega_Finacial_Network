import os
from pathlib import Path

ROOTS = [
    os.path.expanduser("~/Omega-Production"),
]

IGNORE = {".git", "__pycache__", ".zip", ".pyc"}

def scan():
    files = []
    for root in ROOTS:
        for path in Path(root).rglob("*"):
            if path.is_file():
                if any(i in str(path) for i in IGNORE):
                    continue
                files.append(str(path))
    return files

def build_context():
    context = []
    for f in scan():
        try:
            with open(f, "r", errors="ignore") as file:
                data = file.read()
            context.append(f"\n\nFILE: {f}\n{data}\n")
        except:
            pass
    return "\n".join(context)

if __name__ == "__main__":
    print(build_context())
