#!/data/data/com.termux/files/usr/bin/bash

echo "🔱 STARTING OMEGA FINTECH CORE (REAL ARCHITECTURE)"

python3 -c "
from omega_event_bus import publish

print('EVENT BUS ONLINE')

event = {
    'event_id': 'test_001',
    'type': 'AUTH',
    'amount': 100,
    'wallet': 'TREASURY'
}

print(publish(event))
"
