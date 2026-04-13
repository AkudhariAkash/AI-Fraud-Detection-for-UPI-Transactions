import torch
import torch.nn as nn
import numpy as np
import logging
import os
import pandas as pd
import psycopg2

from torch.utils.data import DataLoader, TensorDataset
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import joblib

# Support both package and script execution modes
try:
    from model_service.inference.preprocess import FEATURE_ORDER
except ModuleNotFoundError:
    from inference.preprocess import FEATURE_ORDER


# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

# -----------------------------
# PostgreSQL Config
# -----------------------------
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "dbname": os.getenv("DB_NAME", "upi_fraud"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
    "port": int(os.getenv("DB_PORT", "5432"))
}

# -----------------------------
# Paths
# -----------------------------
BASE_DIR = os.path.dirname(os.path.dirname(__file__))

MODEL_DIR = os.path.join(BASE_DIR, "models")
DL_DIR = os.path.join(MODEL_DIR, "deep_learning")
SCALER_DIR = os.path.join(MODEL_DIR, "scaler")

os.makedirs(DL_DIR, exist_ok=True)
os.makedirs(SCALER_DIR, exist_ok=True)

MODEL_PATH = os.path.join(DL_DIR, "autoencoder.pt")
SCALER_PATH = os.path.join(SCALER_DIR, "autoencoder_scaler.pkl")


# -----------------------------
# Load Data
# -----------------------------
def load_data():
    try:
        logging.info("📥 Loading data from PostgreSQL...")

        conn = psycopg2.connect(**DB_CONFIG)

        query = """
        SELECT f.*
        FROM public.features f
        """

        df = pd.read_sql(query, conn)
        conn.close()

        if df.empty:
            raise ValueError("No data found")

        # Remove txn_id if exists
        df = df.drop(columns=["txn_id"], errors="ignore")

        # Align feature order
        X = df.reindex(columns=FEATURE_ORDER, fill_value=0).values

        logging.info(f"✅ Loaded {len(X)} rows with {X.shape[1]} features")

        return X

    except Exception as e:
        logging.error(f"❌ Data load error: {e}")
        return None


# -----------------------------
# Autoencoder Model
# -----------------------------
class Autoencoder(nn.Module):
    def __init__(self, input_dim):
        super().__init__()

        self.encoder = nn.Sequential(
            nn.Linear(input_dim, 128),
            nn.ReLU(),
            nn.Linear(128, 32),
            nn.ReLU(),
            nn.Linear(32, 16)
        )

        self.decoder = nn.Sequential(
            nn.Linear(16, 32),
            nn.ReLU(),
            nn.Linear(32, 128),
            nn.ReLU(),
            nn.Linear(128, input_dim)
        )

    def forward(self, x):
        return self.decoder(self.encoder(x))


# -----------------------------
# Train Function
# -----------------------------
def train_autoencoder(X, epochs=30, batch_size=256, lr=0.001, patience=5):
    try:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        logging.info(f"🚀 Training on {device}")

        X = np.array(X)

        # -------------------------
        # Scaling
        # -------------------------
        scaler = StandardScaler()
        X = scaler.fit_transform(X)

        joblib.dump(scaler, SCALER_PATH)
        logging.info("✅ Scaler saved")

        # -------------------------
        # Split
        # -------------------------
        X_train, X_val = train_test_split(X, test_size=0.2, random_state=42)

        X_train = torch.tensor(X_train, dtype=torch.float32)
        X_val = torch.tensor(X_val, dtype=torch.float32)

        train_loader = DataLoader(TensorDataset(X_train), batch_size=batch_size, shuffle=True)
        val_loader = DataLoader(TensorDataset(X_val), batch_size=batch_size)

        # -------------------------
        # Model
        # -------------------------
        model = Autoencoder(X.shape[1]).to(device)

        optimizer = torch.optim.Adam(model.parameters(), lr=lr)
        loss_fn = nn.MSELoss()

        best_loss = float("inf")
        patience_counter = 0

        # -------------------------
        # Training Loop
        # -------------------------
        for epoch in range(epochs):
            model.train()
            train_loss = 0

            for batch in train_loader:
                x = batch[0].to(device)

                optimizer.zero_grad()
                recon = model(x)
                loss = loss_fn(recon, x)
                loss.backward()
                optimizer.step()

                train_loss += loss.item()

            train_loss /= len(train_loader)

            # Validation
            model.eval()
            val_loss = 0

            with torch.no_grad():
                for batch in val_loader:
                    x = batch[0].to(device)
                    recon = model(x)
                    val_loss += loss_fn(recon, x).item()

            val_loss /= len(val_loader)

            logging.info(f"Epoch {epoch+1}: Train={train_loss:.6f}, Val={val_loss:.6f}")

            # Early stopping
            if val_loss < best_loss:
                best_loss = val_loss
                patience_counter = 0
                torch.save(model.state_dict(), MODEL_PATH)
                logging.info("💾 Model saved")
            else:
                patience_counter += 1
                if patience_counter >= patience:
                    logging.info("⏹ Early stopping")
                    break

        logging.info("✅ Training completed")

    except Exception as e:
        logging.error(f"❌ Training error: {e}")


# -----------------------------
# MAIN
# -----------------------------
if __name__ == "__main__":
    X = load_data()

    if X is not None:
        train_autoencoder(X)
    else:
        logging.error("❌ Training stopped (no data)")
