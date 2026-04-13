# model-service/train/smote_pipeline.py

from imblearn.over_sampling import SMOTE
import numpy as np
import logging
from collections import Counter

# -----------------------------
# Logging
# -----------------------------
logger = logging.getLogger(__name__)

# -----------------------------
# Apply SMOTE (FINAL VERSION)
# -----------------------------
def apply_smote(X, y, sampling_strategy=0.5, k_neighbors=5):
    """
    Apply SMOTE safely for class imbalance.

    sampling_strategy=0.5 → minority will be 50% of majority
    (better for fraud detection instead of 100% balancing)
    """

    try:
        # -------------------------
        # Convert to numpy
        # -------------------------
        X = np.array(X, dtype=np.float32)
        y = np.array(y)

        # -------------------------
        # Basic validation
        # -------------------------
        if len(X) == 0 or len(y) == 0:
            logger.warning("⚠️ Empty dataset. Skipping SMOTE.")
            return X, y

        if len(X) != len(y):
            logger.error("❌ X and y size mismatch")
            return X, y

        # -------------------------
        # Class distribution
        # -------------------------
        counter = Counter(y)
        logger.info(f"📊 Before SMOTE: {counter}")

        # -------------------------
        # Edge cases
        # -------------------------
        if len(counter) < 2:
            logger.warning("⚠️ Only one class present. Skipping SMOTE.")
            return X, y

        min_class = min(counter.values())

        if min_class < 2:
            logger.warning("⚠️ Too few minority samples. Skipping SMOTE.")
            return X, y

        # -------------------------
        # Adjust k_neighbors safely
        # -------------------------
        if min_class <= k_neighbors:
            k_neighbors = max(1, min_class - 1)
            logger.warning(f"⚠️ Adjusted k_neighbors to {k_neighbors}")

        # -------------------------
        # Apply SMOTE
        # -------------------------
        smote = SMOTE(
            sampling_strategy=sampling_strategy,  # 🔥 IMPORTANT
            k_neighbors=k_neighbors,
            random_state=42
        )

        X_res, y_res = smote.fit_resample(X, y)

        # -------------------------
        # Ensure dtype consistency
        # -------------------------
        X_res = np.array(X_res, dtype=np.float32)
        y_res = np.array(y_res)

        # -------------------------
        # After stats
        # -------------------------
        new_counter = Counter(y_res)
        logger.info(f"📊 After SMOTE: {new_counter}")

        return X_res, y_res

    except Exception as e:
        logger.error(f"❌ SMOTE error: {e}")

        # fallback → return original
        return np.array(X, dtype=np.float32), np.array(y)