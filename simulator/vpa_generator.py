# simulator/vpa_generator.py

import random
from config import BANK_SUFFIX, MERCHANTS

# -----------------------------
# Name generator (50+ realistic Indian names)
# -----------------------------
def random_name():
    prefixes = [
        "rahul", "akash", "suresh", "kiran", "vamsi", "ravi", "anil",
        "praveen", "manoj", "sunil", "deepak", "arjun", "naveen", "mahesh",
        "rajesh", "sandeep", "vinay", "harish", "sai", "teja",
        "chandu", "gopal", "srikanth", "lokesh", "naresh", "ganesh",
        "venkat", "srinivas", "ramesh", "krishna", "mohan", "shiva",
        "durga", "bhaskar", "prasad", "yash", "rohit", "amit",
        "vikas", "rahuldev", "karthik", "tarun", "aditya", "abhishek",
        "nithin", "pavan", "dinesh", "ajay", "raghu", "surya"
    ]

    # 3–4 digit suffix for uniqueness
    suffix = str(random.randint(100, 9999))
    return random.choice(prefixes) + suffix


# -----------------------------
# Generate user VPA
# -----------------------------
def generate_user_vpa():
    return f"{random_name()}@{random.choice(BANK_SUFFIX)}"


# -----------------------------
# Generate merchant VPA
# -----------------------------
def generate_merchant_vpa():
    return random.choice(MERCHANTS)


# -----------------------------
# Generate full VPA pool
# -----------------------------
def generate_vpa_pool(n=10000):
    vpas = set()

    user_target = int(n * 0.8)
    merchant_target = n - user_target

    # Generate unique user VPAs
    while len(vpas) < user_target:
        vpas.add(generate_user_vpa())

    # Add merchants (allow duplicates for realism)
    merchant_list = [generate_merchant_vpa() for _ in range(merchant_target)]

    # Combine and shuffle
    final_list = list(vpas) + merchant_list
    random.shuffle(final_list)

    return final_list