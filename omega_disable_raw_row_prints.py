import os

TARGET_FILES = [
    "omega_runtime_probe.py",
    "checkpoints_latest/omega_runtime_probe.py",
    "omega_db_alignment_patch_v1.py"
]

for path in TARGET_FILES:
    if not os.path.exists(path):
        continue

    with open(path, "r") as f:
        data = f.read()

    # HARD DISABLE RAW DEBUG PRINTS
    data = data.replace("print(rows)", "# DISABLED_RAW_PRINT(rows)")

    with open(path, "w") as f:
        f.write(data)

print("🧼 RAW ROW PRINTS DISABLED (SAFE MODE)")
