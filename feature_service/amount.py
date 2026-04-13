# feature-service/amount.py

import numpy as np


def compute_amount_features(amount, history):
    """
    Compute amount-based features for fraud detection.
    """

    # -----------------------------
    # Handle history safely
    # -----------------------------
    avg = history.get("avg", 1000)
    std = history.get("std", 500)
    max_amt = history.get("max", avg * 2)
    min_amt = history.get("min", 0)

    # Avoid division by zero
    std = std if std > 0 else 1

    # -----------------------------
    # Core Features
    # -----------------------------
    zscore = (amount - avg) / std
    amount_vs_avg = amount / (avg + 1)
    amount_vs_max = amount / (max_amt + 1)

    # -----------------------------
    # Behavioral Features
    # -----------------------------
    is_high = int(amount > avg * 2)         # unusually high
    is_low = int(amount < avg * 0.5)        # unusually low
    is_round = int(amount % 100 == 0)       # suspicious pattern

    # -----------------------------
    # Log Transformation
    # -----------------------------
    log_amount = np.log1p(amount)

    # -----------------------------
    # Range Features
    # -----------------------------
    range_position = (amount - min_amt) / (max_amt - min_amt + 1)

    return {
        "amount": amount,
        "amount_zscore": zscore,
        "amount_vs_avg": amount_vs_avg,
        "amount_vs_max": amount_vs_max,
        "amount_log": log_amount,
        "amount_range_pos": range_position,
        "is_high_amount": is_high,
        "is_low_amount": is_low,
        "is_round_amount": is_round
    }