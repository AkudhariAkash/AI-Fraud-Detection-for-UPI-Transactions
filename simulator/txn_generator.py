# simulator/txn_generator.py

import random
import time
import uuid
from config import *
from fraud_injector import inject_fraud


def generate_device(sender, device_history):
    if sender in device_history and random.random() < 0.8:
        return random.choice(device_history[sender])
    else:
        device = f"device_{random.randint(1, DEVICE_POOL_SIZE)}"
        device_history.setdefault(sender, []).append(device)
        return device


def generate_amount(sender, history):
    if sender in history:
        avg = sum(history[sender]) / len(history[sender])
        return round(random.uniform(0.5 * avg, 1.5 * avg), 2)
    else:
        return round(random.uniform(MIN_AMOUNT, 5000), 2)


def generate_txn(vpas, history, device_history):
    sender = random.choice(vpas)
    receiver = random.choice(vpas)

    while receiver == sender:
        receiver = random.choice(vpas)

    current_time = time.time()
    hour = time.localtime().tm_hour

    amount = generate_amount(sender, history)
    device_id = generate_device(sender, device_history)

    txn = {
        "txn_id": str(uuid.uuid4()),
        "sender": sender,
        "receiver": receiver,
        "amount": amount,
        "device_id": device_id,
        "timestamp": current_time,
        "hour": hour,
        "city": random.choice(CITIES),
        "fraud_label": 0,
        "fraud_type": None
    }

    # Maintain history
    history.setdefault(sender, []).append(amount)
    if len(history[sender]) > 20:
        history[sender].pop(0)

    # Inject fraud
    txn, fraud_type = inject_fraud(txn, history, device_history)

    # ✅ FINAL FORCE (CRITICAL FIX)
    if fraud_type is not None:
        txn["fraud_label"] = 1
    else:
        txn["fraud_label"] = 0

    return txn