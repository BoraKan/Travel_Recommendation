import joblib
import pandas as pd
from pathlib import Path

from sklearn.model_selection import train_test_split
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from sklearn.ensemble import GradientBoostingRegressor

FEATURES_CAT = [
    "Category / Type",
    "Average Cost / Budget Level",
    "Season Suitability",
    "Climate Type",
]

POP_COL = "Popularity Score"
RATING_COL = "Average Rating"
ALPHA = 0.70  # rating ağırlığı

def _minmax(x, xmin, xmax):
    return (x - xmin) / (xmax - xmin + 1e-9)

def main():
    root = Path(__file__).parent.parent
    csv_path = root / "world_cities_labeled.csv"

    out_dir = Path(__file__).parent / "models"
    out_dir.mkdir(parents=True, exist_ok=True)

    # yeni bundle adı (eskiyle karışmasın)
    out_path = out_dir / "utility_bundle.joblib"

    df = pd.read_csv(csv_path)

    # numeric
    df[RATING_COL] = pd.to_numeric(df[RATING_COL], errors="coerce")
    df[POP_COL] = pd.to_numeric(df[POP_COL], errors="coerce")
    df = df.dropna(subset=FEATURES_CAT + [RATING_COL, POP_COL]).copy()

    # string standardizasyonu
    for col in ["Category / Type", "Season Suitability", "Climate Type"]:
        df[col] = df[col].astype(str).str.strip().str.lower()
    df["Average Cost / Budget Level"] = df["Average Cost / Budget Level"].astype(str).str.strip()

    # target = rating + popularity (normalize ederek)
    rating = df[RATING_COL].to_numpy(dtype=float)
    pop = df[POP_COL].to_numpy(dtype=float)

    rmin, rmax = float(rating.min()), float(rating.max())
    pmin, pmax = float(pop.min()), float(pop.max())

    rating_norm = _minmax(rating, rmin, rmax)
    pop_norm = _minmax(pop, pmin, pmax)

    utility = ALPHA * rating_norm + (1 - ALPHA) * pop_norm

    X = df[FEATURES_CAT]
    y = utility

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    preprocess = ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), FEATURES_CAT),
        ]
    )

    reg = GradientBoostingRegressor(
        n_estimators=500,
        learning_rate=0.05,
        max_depth=4,
        random_state=42
    )

    model = Pipeline(steps=[("preprocess", preprocess), ("model", reg)])
    model.fit(X_train, y_train)

    bundle = {
        "model": model,
        "alpha": float(ALPHA),
        "features_cat": FEATURES_CAT,
        "pop_col": POP_COL,
        "rating_col": RATING_COL,
        # utility normalize için saklıyoruz
        "rating_min": rmin,
        "rating_max": rmax,
        "pop_min": pmin,
        "pop_max": pmax,
        "target": "utility_score",
    }

    joblib.dump(bundle, out_path)
    print("Saved:", out_path)

if __name__ == "__main__":
    main()
