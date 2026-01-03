"""
City Service - Handles CSV data loading, filtering, and offline-first recommendations.
"""

from __future__ import annotations

import joblib
import pandas as pd
from typing import List, Dict, Optional, Any, Tuple
from pathlib import Path
import numpy as np


class CityService:
    """Service for loading and filtering city data from CSV."""

    def __init__(self, csv_path: str | None = None):
        # Default path: project_root/world_cities_labeled.csv (backend is inside project_root/backend)
        if csv_path is None:
            csv_path = Path(__file__).resolve().parent.parent / "world_cities_labeled.csv"

        self.csv_path = str(csv_path)
        self.df = pd.read_csv(csv_path)
        self._clean_data()

        # ------------------------------
        # Load ML bundle (optional)
        # ------------------------------
        bundle_path = Path(__file__).resolve().parent / "models" / "rating_bundle.joblib"
        if bundle_path.exists():
            self.bundle = joblib.load(bundle_path)
            print(f"ML model bundle loaded: {bundle_path}")
        else:
            self.bundle = None
            print(f"ML model bundle NOT found, fallback mode. Expected: {bundle_path}")

    # ------------------------------
    # Cleaning / normalization
    # ------------------------------

    def _clean_data(self) -> None:
        # Standardize column names
        self.df.columns = self.df.columns.str.strip()

        # Standardize string values
        for col in ["Category / Type", "Season Suitability", "Climate Type", "Average Cost / Budget Level"]:
            if col in self.df.columns:
                self.df[col] = self.df[col].astype(str).str.strip().str.lower()

    @staticmethod
    def _minmax(x: np.ndarray, xmin: float, xmax: float) -> np.ndarray:
        return (x - xmin) / (xmax - xmin + 1e-9)

    @staticmethod
    def _norm_list(vals: Optional[List[str]]) -> Optional[List[str]]:
        if not vals:
            return None
        out: List[str] = []
        for v in vals:
            s = str(v).strip().lower()
            if s:
                out.append(s)
        return out or None

    @staticmethod
    def _normalize_seasons(seasons: Optional[List[str]]) -> Optional[List[str]]:
        seasons = CityService._norm_list(seasons)
        if not seasons:
            return None
        alias = {
            "all season": "all-season",
            "all_season": "all-season",
            "allseason": "all-season",
        }
        return [alias.get(s, s) for s in seasons]

    # ------------------------------
    # UI helpers
    # ------------------------------

    def get_filter_options(self) -> Dict[str, List[str]]:
        """Get all unique filter options for the UI."""
        return {
            "categories": sorted(self.df["Category / Type"].dropna().unique().tolist()),
            "seasons": sorted(self.df["Season Suitability"].dropna().unique().tolist()),
            "climates": sorted(self.df["Climate Type"].dropna().unique().tolist()),
        }

    # ------------------------------
    # Core filtering / ranking
    # ------------------------------

    def filter_cities(
        self,
        categories: Optional[List[str]] = None,
        seasons: Optional[List[str]] = None,
        climates: Optional[List[str]] = None,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """Strict filtering. Returns up to `limit` cities."""

        categories = self._norm_list(categories)
        seasons = self._normalize_seasons(seasons)
        climates = self._norm_list(climates)

        filtered_df = self.df.copy()

        if categories:
            filtered_df = filtered_df[filtered_df["Category / Type"].isin(categories)]
        if seasons:
            filtered_df = filtered_df[filtered_df["Season Suitability"].isin(seasons)]
        if climates:
            filtered_df = filtered_df[filtered_df["Climate Type"].isin(climates)]

        if filtered_df.empty:
            return []

        # ---------
        # ML scoring (optional)
        # ---------
        if self.bundle is not None:
            try:
                model = self.bundle["model"]
                alpha = float(self.bundle.get("alpha", 0.5))

                rmin, rmax = float(self.bundle["rating_min"]), float(self.bundle["rating_max"])
                pmin, pmax = float(self.bundle["pop_min"]), float(self.bundle["pop_max"])

                pop_col = self.bundle["pop_col"]
                features_cat = self.bundle["features_cat"]

                X = filtered_df[features_cat + [pop_col]]
                pred_rating = model.predict(X)

                pred_rating_norm = self._minmax(np.asarray(pred_rating, dtype=float), rmin, rmax)
                pop_norm = self._minmax(filtered_df[pop_col].to_numpy(dtype=float), pmin, pmax)

                final_score = alpha * pred_rating_norm + (1 - alpha) * pop_norm

                filtered_df = filtered_df.copy()
                filtered_df["PredRating"] = pred_rating
                filtered_df["FinalScore"] = final_score

                filtered_df = filtered_df.sort_values("FinalScore", ascending=False).head(limit)

            except Exception as e:
                # If anything goes wrong with bundle, do NOT fail the app.
                print("[CityService] ML scoring failed, falling back to rating sort:", repr(e))
                filtered_df = filtered_df.sort_values("Average Rating", ascending=False).head(limit)
        else:
            filtered_df = filtered_df.sort_values("Average Rating", ascending=False).head(limit)

        # Output dicts
        cities: List[Dict[str, Any]] = []
        for _, row in filtered_df.iterrows():
            cities.append(
                {
                    "city": row.get("City"),
                    "country": row.get("Country"),
                    "category": row.get("Category / Type"),
                    "budget": row.get("Average Cost / Budget Level"),
                    "season": row.get("Season Suitability"),
                    "climate": row.get("Climate Type"),
                    "popularity": int(row.get("Popularity Score", 0)) if pd.notna(row.get("Popularity Score", 0)) else 0,
                    "rating": float(row.get("Average Rating", 0.0)) if pd.notna(row.get("Average Rating", 0.0)) else 0.0,
                    "pred_rating": float(row["PredRating"]) if "PredRating" in row and pd.notna(row["PredRating"]) else None,
                    "final_score": float(row["FinalScore"]) if "FinalScore" in row and pd.notna(row["FinalScore"]) else None,
                }
            )
        return cities

    # ------------------------------
    # Offline-first: always return 5 (relax filters if needed)
    # ------------------------------

    def recommend_5(
        self,
        categories: Optional[List[str]] = None,
        seasons: Optional[List[str]] = None,
        climates: Optional[List[str]] = None,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """Try strict -> relax filters progressively until we collect `limit` unique cities."""

        categories = self._norm_list(categories)
        seasons = self._normalize_seasons(seasons)
        climates = self._norm_list(climates)

        # Prefer to keep climate if user selected it.
        # Relax season before climate.
        attempts = []

        # 1) strict
        attempts.append((categories, seasons, climates))

        # 2) relax season first (keep climate)
        attempts.append((categories, None, climates))

        # 3) relax category second (keep climate)
        attempts.append((None, seasons, climates))
        attempts.append((None, None, climates))

        # 4) only if still not enough, relax climate
        attempts.append((categories, seasons, None))
        attempts.append((categories, None, None))
        attempts.append((None, seasons, None))
        attempts.append((None, None, None))

        picked: List[Dict[str, Any]] = []
        seen: set[Tuple[Any, Any]] = set()

        for cats, seas, clims in attempts:
            batch = self.filter_cities(categories=cats, seasons=seas, climates=clims, limit=limit)
            for c in batch:
                key = (c.get("city"), c.get("country"))
                if key in seen:
                    continue
                seen.add(key)
                picked.append(c)
                if len(picked) >= limit:
                    return picked

        return picked

    # ------------------------------
    # LLM context (always from the chosen top-5)
    # ------------------------------

    def build_context_from_cities(self, cities: List[Dict[str, Any]]) -> str:
        if not cities:
            return "[CITIES]\n(empty)\n[/CITIES]"

        lines = ["[CITIES]"]
        for c in cities:
            lines.append(
                f"- {c['city']}, {c['country']} | "
                f"type={c['category']} | season={c['season']} | climate={c['climate']} | "
                f"budget={c['budget']} | popularity={c['popularity']} | rating={c['rating']}"
            )
        lines.append("[/CITIES]")
        return "\n".join(lines)


# Singleton instance
_city_service: Optional[CityService] = None


def get_city_service() -> CityService:
    global _city_service
    if _city_service is None:
        _city_service = CityService()
    return _city_service
