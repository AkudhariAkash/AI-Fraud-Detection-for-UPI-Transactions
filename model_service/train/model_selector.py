# model-service/train/model_selector.py

import logging

# -----------------------------
# Logger (BEST PRACTICE)
# -----------------------------
logger = logging.getLogger(__name__)

# -----------------------------
# Default Weights
# -----------------------------
DEFAULT_WEIGHTS = {
    "recall": 0.5,
    "f2": 0.3,
    "auc": 0.2
}

# -----------------------------
# Normalize Weights
# -----------------------------
def normalize_weights(weights):
    try:
        total = sum(weights.values())

        if total == 0:
            logger.warning("⚠️ Weight sum is 0, using defaults")
            return DEFAULT_WEIGHTS

        return {k: v / total for k, v in weights.items()}

    except Exception as e:
        logger.error(f"❌ Weight normalization error: {e}")
        return DEFAULT_WEIGHTS


# -----------------------------
# Safe Metric Value
# -----------------------------
def safe_metric(value):
    try:
        value = float(value)

        # clamp between 0 and 1
        if value < 0:
            return 0.0
        elif value > 1:
            return 1.0

        return value

    except:
        return 0.0


# -----------------------------
# Compute Score
# -----------------------------
def compute_score(metrics, weights):
    score = 0.0

    for key, weight in weights.items():
        value = safe_metric(metrics.get(key, 0))
        score += weight * value

    return score


# -----------------------------
# Select Best Model
# -----------------------------
def select_best_model(results, weights=None):
    """
    Select best model using weighted metrics.

    Returns:
        best_name, best_model, best_score
    """

    try:
        if not results:
            raise ValueError("No models provided")

        weights = normalize_weights(weights or DEFAULT_WEIGHTS)

        best_score = float("-inf")
        best_model = None
        best_name = None
        best_metrics = None

        for name, res in results.items():
            try:
                model = res.get("model")

                if model is None:
                    logger.warning(f"⚠️ Skipping {name}, model is None")
                    continue

                metrics = {
                    "recall": res.get("recall", 0),
                    "f2": res.get("f2", 0),
                    "auc": res.get("auc", 0)
                }

                score = compute_score(metrics, weights)

                logger.info(
                    f"Model: {name} | Score: {score:.4f} | "
                    f"Recall: {metrics['recall']:.4f}, "
                    f"F2: {metrics['f2']:.4f}, "
                    f"AUC: {metrics['auc']:.4f}"
                )

                # -------------------------
                # Selection logic
                # -------------------------
                if score > best_score:
                    best_score = score
                    best_model = model
                    best_name = name
                    best_metrics = metrics

                # Tie-breaker (IMPORTANT)
                elif abs(score - best_score) < 1e-6 and best_metrics:
                    # prioritize recall (fraud detection critical)
                    if metrics["recall"] > best_metrics["recall"]:
                        best_model = model
                        best_name = name
                        best_metrics = metrics

            except Exception as e:
                logger.error(f"❌ Error evaluating model {name}: {e}")

        if best_model is None:
            raise ValueError("No valid model found")

        logger.info(
            f"🏆 Best Model: {best_name} | "
            f"Score: {best_score:.4f} | Metrics: {best_metrics}"
        )

        return best_name, best_model, best_score

    except Exception as e:
        logger.error(f"❌ Model selection error: {e}")
        return None, None, 0.0