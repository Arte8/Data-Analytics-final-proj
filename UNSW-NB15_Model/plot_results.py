from pathlib import Path

import numpy as np
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import ConfusionMatrixDisplay

results_dir = Path(__file__).resolve().parent / "results-rerun"
metrics = pd.read_csv(results_dir / "metrics.csv")
test = metrics.loc[metrics["split"].eq("Test")].set_index("model")
forest = test.loc["Random forest"]

fig, (comparison, matrix) = plt.subplots(
    1, 2, figsize=(11, 5), layout="constrained"
)

test[["ap", "fpr"]].rename(columns={
    "ap": "Average precision",
    "fpr": "False-positive rate",
}).plot.bar(ax=comparison, rot=0, color=["#087F83", "#C46A36"])

comparison.set(title="Held-out test comparison", xlabel="", ylim=(0, 1.12))
for bars in comparison.containers:
    comparison.bar_label(bars, fmt="%.3f", padding=3)

counts = [
    [int(forest["tn"]), int(forest["fp"])],
    [int(forest["fn"]), int(forest["tp"])],
]
ConfusionMatrixDisplay(
        confusion_matrix=np.asarray(counts, dtype=int),
    display_labels=["Benign", "Malicious"],
).plot(ax=matrix, cmap="Blues", colorbar=False, values_format=",d")

matrix.set_title("Random Forest at the 0.50 cutoff")
fig.savefig(results_dir / "test_results.png", dpi=200)