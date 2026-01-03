import pandas as pd
from itertools import product

CSV_PATH = "world_cities_labeled.csv"  # dosya yolunu gerekirse düzelt

df = pd.read_csv(CSV_PATH)

cats = sorted(df["Category / Type"].dropna().unique())
seasons = sorted(df["Season Suitability"].dropna().unique())
climates = sorted(df["Climate Type"].dropna().unique())

# full grid
grid = pd.DataFrame(list(product(cats, seasons, climates)),
                    columns=["Category / Type", "Season Suitability", "Climate Type"])

counts = (
    df.groupby(["Category / Type", "Season Suitability", "Climate Type"])
      .size()
      .reset_index(name="count")
)

merged = grid.merge(counts, on=["Category / Type", "Season Suitability", "Climate Type"], how="left")
merged["count"] = merged["count"].fillna(0).astype(int)

print("\n=== Coverage Summary ===")
print("Total combos:", len(merged))
print("Combos with 0:", (merged["count"] == 0).sum())
print("Combos with 1-4:", ((merged["count"] > 0) & (merged["count"] < 5)).sum())
print("Combos with >=5:", (merged["count"] >= 5).sum())

print("\n=== Worst combos (count asc) ===")
print(merged.sort_values("count").head(20).to_string(index=False))

merged.to_csv("coverage_report.csv", index=False)
print("\nSaved: coverage_report.csv")
