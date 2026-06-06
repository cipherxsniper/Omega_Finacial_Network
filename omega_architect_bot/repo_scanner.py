import os

SCAN_ROOT = os.path.abspath("..")

def scan_repo():
    files = []
    for root, _, fns in os.walk(SCAN_ROOT):
        for f in fns:
            if f.endswith(".py") or f.endswith(".sh") or f.endswith(".sql"):
                files.append(os.path.join(root, f))
    return files


def quick_index():
    files = scan_repo()

    index = {
        "total_files": len(files),
        "samples": files[:50]
    }

    return index


if __name__ == "__main__":
    print(quick_index())
