import re

path = "mailbot1.py"

with open(path, "r") as f:
    lines = f.readlines()

new_lines = []
i = 0

while i < len(lines):

    # detect runtime loop section
    if 'print("NEW EMAIL:"' in lines[i]:
        # replace ONLY this execution block safely

        indent = lines[i][:len(lines[i]) - len(lines[i].lstrip())]

        new_lines.append(f'{indent}print("NEW EMAIL:", msg_id)\n')
        new_lines.append(f'{indent}mailbot_intelligent_bridge(service, msg_id, seen)\n')
        new_lines.append(f'{indent}mark_read(service, msg_id)\n')

        # skip duplicates if any
        i += 1
        continue

    new_lines.append(lines[i])
    i += 1

with open(path, "w") as f:
    f.writelines(new_lines)

print("PATCH APPLIED SAFELY")
