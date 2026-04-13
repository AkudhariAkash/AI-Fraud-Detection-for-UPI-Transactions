# UPI AI Fraud Detection

A full end-to-end UPI fraud detection platform with transaction simulation, feature engineering, multi-model ML inference, fraud graph analysis, GenAI explanations using Gemini 2.5 Flash, and gateway orchestration.

## Repository Structure

- `simulator/`
  - `producer.py` — Kafka producer that generates ~500 transactions per second
  - `fraud_injector.py` — Injects 10 realistic fraud patterns
  - `vpa_generator.py` — Generates 10,000 Indian UPI VPAs
  - `Dockerfile`
- `feature-service/`
  - `app.py` — Kafka consumer + feature computation service
  - `velocity.py` — Redis sliding-window velocity features
  - `device.py` — Device consistency and risk features
  - `graph_features.py` — NetworkX PageRank and community features
  - `geo.py` — Geo-impossible transaction detection
  - `Dockerfile`
- `ml-service/`
  - `app.py` — FastAPI `/score` endpoint + Kafka consumer
  - `models/`
    - `isolation_forest.py` — Isolation Forest training + inference
    - `autoencoder.py` — PyTorch autoencoder for anomaly scoring
    - `xgboost_model.py` — Gradient boosted model with SMOTE and SHAP explainability
  - `ensemble.py` — Weighted ensemble combiner across models
  - `risk_tier.py` — Four-tier risk classification and thresholding
  - `drift_monitor.py` — Population Stability Index (PSI) drift monitoring
  - `mlflow_client.py` — Experiment logging to MLflow
  - `Dockerfile`
- `graph-service/`
  - `app.py` — Celery async worker and graph manager
  - `community.py` — Louvain community detection, star/chain fraud patterns
  - `escalator.py` — Score escalation publisher
  - `Dockerfile`
- `genai-service/`
  - `explainer.py` — Fraud context builder and LLM streaming client
  - `pattern_matcher.py` — Pattern DB matching logic
  - `prompts.py` — Analyst report prompt with 5 sections
  - `Dockerfile`
- `gateway-simulator/`
  - `app.py` — FastAPI gateway mock with `/hold`, `/block`, `/release`, `/status`
  - `failure_sim.py` — 2% failure injection plus jitter
  - `Dockerfile`
- `api-gateway/`
  - `main.py` — Main FastAPI app and SSE orchestration
  - `metrics.py` — Prometheus metric definitions
  - `Dockerfile`
- `frontend/`
  - `src/components/` — React components for dashboard, alerts, network graph, heatmap
  - `Dockerfile`
- `observability/` — Prometheus, Grafana, Loki configuration
- `notebooks/` — Model training, SHAP analysis, EDA notebooks
- `tests/` — `pytest`, Playwright E2E, and load tests
- `docker-compose.yml` — Local multi-service orchestration
- `.env.example` — Example environment variables

## Architecture Overview

1. `simulator/` generates synthetic UPI transactions and labels fraud cases.
2. `feature-service/` enriches raw events with velocity, device, graph, and geo features.
3. `ml-service/` scores transactions using a multi-model ensemble and selects the best model by performance.
4. `graph-service/` analyzes fraud connectivity and elevates suspicious networks.
5. `genai-service/` creates human-readable fraud explanations using Gemini 2.5 Flash.
6. `gateway-simulator/` provides a mock payment gateway API for hold/block/release flows.
7. `api-gateway/` exposes an operational dashboard API and streams alerts to the frontend.

## Key Capabilities

- Multi-model inference ensemble: Isolation Forest, Autoencoder, XGBoost, plus additional candidate models
- Best model selection based on performance metrics like ROC-AUC, F1, precision, recall
- Fraud pattern detection with graph analytics and network community scoring
- GenAI fraud explanation using `gemini-2.5-flash`
- Risk tiers and gateway action recommendations
- Observability with Prometheus / Grafana / Loki

## Environment Variables

Use `.env.example` as a starting point and copy it to `.env` before running.

```env
KAFKA_BOOTSTRAP_SERVERS=localhost:9092
REDIS_URL=redis://localhost:6379/0
MLFLOW_TRACKING_URI=http://localhost:5000
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
```

## Getting Started

1. Install Python dependencies.
2. Build service containers with `docker-compose up --build`.
3. Start Kafka, Redis, and the API gateway.
4. Run the simulator to emit transactions.
5. Monitor scores, alerts, and GenAI explanations in the frontend.

## Auto-Heal (Windows PowerShell)

Use the built-in watchdog script to automatically detect and recover common local failures such as `ERR_CONNECTION_RESET`:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\auto_heal.ps1 -Watch -IntervalSeconds 20
```

One-time health check only:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\auto_heal.ps1
```

## Notes

- The `ml-service/` ensemble is designed to evaluate and choose the best performing model automatically.
- The `genai-service/` uses Gemini 2.5 Flash for analyst-ready fraud narrative generation.
- Real UPI deployments should replace synthetic generation with secure transaction ingestion and proper compliance controls.
