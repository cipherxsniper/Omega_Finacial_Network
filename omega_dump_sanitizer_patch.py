import os

TARGET_FILE = "omega_dump.txt"

if os.path.exists(TARGET_FILE):
    with open(TARGET_FILE, "r") as f:
        data = f.read()

    # REMOVE RAW OBJECT PRINTING
    data = data.replace("print(rows)", "print('[DISABLED RAW ROW DUMP]')")
    data = data.replace("print(rows)", "# sanitized")

    with open(TARGET_FILE, "w") as f:
        f.write(data)

print("🧼 omega_dump.txt sanitized (raw row prints disabled)")
