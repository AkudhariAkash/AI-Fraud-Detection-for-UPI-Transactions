# simulator/fraud_injector.py

import random

FRAUD_TYPES = [
    "VELOCITY_SPIKE",
    "LARGE_AMOUNT",
    "NEW_DEVICE",
    "NIGHT_FRAUD",
    "MULE_CHAIN",
    "VPA_IMPERSONATION"
]

counter = 0  # global counter

def inject_fraud(txn, history, device_history):
    global counter

    txn["fraud_label"] = 0
    txn["fraud_type"] = None

    counter += 1

    # ✅ EXACT 15 out of 100
    if counter % 100 <= 15:
        fraud_type = random.choice(FRAUD_TYPES)

        if fraud_type == "VELOCITY_SPIKE":
            txn["amount"] = random.randint(10, 200)

        elif fraud_type == "LARGE_AMOUNT":
            txn["amount"] = random.randint(100000, 200000)

        elif fraud_type == "NEW_DEVICE":
            txn["device_id"] = f"new_device_{random.randint(100000,999999)}"

        elif fraud_type == "NIGHT_FRAUD":
            txn["hour"] = random.choice([1, 2, 3, 4])

        elif fraud_type == "MULE_CHAIN":
            txn["chain"] = True

        elif fraud_type == "VPA_IMPERSONATION":
            txn["receiver"] = random.choice([
                "amaz0n@ybl",
                "flipkartt@ibl",
                "sw1ggy@oksbi"
            ])

        txn["fraud_label"] = 1
        txn["fraud_type"] = fraud_type

        return txn, fraud_type

    return txn, None