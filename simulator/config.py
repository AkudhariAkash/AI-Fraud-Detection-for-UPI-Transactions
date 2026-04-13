import os

# simulator/config.py

KAFKA_BROKER = os.getenv("KAFKA_BROKER", "127.0.0.1:9092")
TOPIC = os.getenv("KAFKA_TOPIC", "upi_transactions")

TXN_RATE_PER_SEC = 500
TOTAL_VPAS = 10000

FRAUD_RATE = 0.15  

DEVICE_POOL_SIZE = 20000

MAX_AMOUNT = 200000
MIN_AMOUNT = 1

CITIES = ["Hyderabad", "Mumbai", "Delhi", "Bangalore", "Chennai"]
BANK_SUFFIX = ["oksbi", "ybl", "ibl", "okhdfc"]

MERCHANTS = ["amazon@ybl", "flipkart@ibl", "swiggy@oksbi", "zomato@ybl"]

TIME_ACCELERATION = 100
