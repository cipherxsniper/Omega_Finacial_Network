import os

files = [
    "bank",
    "omega_postgres.py",
    "omega_bank_shell.py",
    "omega_control_plane_terminal.py"
]

for f in files:
    if os.path.exists(f):
        with open(f, "r") as x:
            data = x.read()

        # HARD DISABLE PSQL MODE BLOCKS
        data = data.replace("PSQL MODE", "DISABLED_PSQL_MODE")
        data = data.replace("ORDER BY created_at DESC NULLS LAST", "ORDER BY created_at DESC")

        with open(f, "w") as x:
            x.write(data)

print("🧨 PSQL MODE DISABLED (fallback renderer killed)")
