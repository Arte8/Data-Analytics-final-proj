"""Train and evaluate binary flow classifiers. Run: python unsw_model.py data"""
import argparse
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score,
                             precision_score, recall_score, PrecisionRecallDisplay)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

CATEGORICAL = ["proto", "state"]
NUMERIC = ["dur", "sbytes", "dbytes", "spkts", "dpkts"]
FEATURES = CATEGORICAL + NUMERIC
SEED = 42

def evaluate(model, data):
    y = data.label
    probability = model.predict_proba(data[FEATURES])[:, 1]
    predicted = probability >= 0.5
    tn, fp, fn, tp = confusion_matrix(y, predicted, labels=[0, 1]).ravel()
    return dict(ap=average_precision_score(y, probability),
                precision=precision_score(y, predicted, zero_division=0),
                recall=recall_score(y, predicted, zero_division=0),
                f1=f1_score(y, predicted, zero_division=0),
                fpr=fp / (fp + tn), tn=tn, fp=fp, fn=fn, tp=tp)

def plot_test_results(metrics, output_dir):
    """Save a model comparison and confusion matrix for the held-out test set."""
    test = metrics.loc[metrics["split"] == "Test"].set_index("model")
    models = ["Logistic regression", "Random forest"]
    forest = test.loc["Random forest"]

    fig, (comparison, matrix) = plt.subplots(
        1, 2, figsize=(12, 5), layout="constrained"
    )

    positions = [0, 1]
    width = 0.32

    for model, offset, color in zip(models, [-width / 2, width / 2],
                                    ["#657991", "#087F83"]):
        row = test.loc[model]
        bars = comparison.bar(
            [position + offset for position in positions],
            [row["ap"], row["fpr"]],
            width,
            label=model,
            color=color,
        )
        comparison.bar_label(
            bars, labels=[f'{row["ap"]:.3f}', f'{row["fpr"]:.1%}'], padding=4
        )

    comparison.set_xticks(
        positions, ["Average precision\nHigher is better",
                    "False-positive rate\nLower is better"]
    )
    comparison.set(ylim=(0, 1.17), title="Model comparison")
    comparison.legend(loc="upper right", frameon=False)
    comparison.set_axisbelow(True)
    comparison.grid(axis="y", alpha=0.2)

    counts = [
        [int(forest["tn"]), int(forest["fp"])],
        [int(forest["fn"]), int(forest["tp"])],
    ]

    for actual, row in enumerate(counts):
        for predicted, count in enumerate(row):
            color = "#D6EEEE" if actual == predicted else "#FCE4D2"
            matrix.add_patch(
                plt.Rectangle((predicted, actual), 0.97, 0.97, color=color)
            )
            matrix.text(
                predicted + 0.485,
                actual + 0.485,
                f"{count:,}\n{count / sum(row):.2%}",
                ha="center",
                va="center",
                fontsize=14,
            )

    matrix.set(
        xlim=(0, 2),
        ylim=(2, 0),
        xlabel="Predicted label",
        ylabel="Actual label",
        title="Random Forest at the 0.50 cutoff",
    )
    matrix.set_xticks([0.485, 1.485], ["Benign", "Malicious"])
    matrix.set_yticks([0.485, 1.485], ["Benign", "Malicious"])
    matrix.tick_params(length=0)
    matrix.set_aspect("equal")

    test_size = sum(map(sum, counts))
    fig.suptitle(f"UNSW-NB15 held-out test results ({test_size:,} flows)")
    fig.supxlabel("Confusion matrix percentages are within each actual class.")
    fig.savefig(output_dir / "test_results.png", dpi=200)
    plt.close(fig)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("data", type=Path)
    parser.add_argument("--output", type=Path, default=Path("results"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    train, test = [
        pd.read_csv(args.data / f"UNSW_NB15_{split}-set.csv")
        for split in ("training", "testing")
    ]
    if len(train) != 175341 or len(test) != 82332:
        raise ValueError("Use the 175,341-row file for training and the 82,332-row file for testing, as documented by UNSW.")
    for frame in (train, test):
        if frame[FEATURES + ["label"]].isna().any().any():
            raise ValueError("Selected fields contain missing values.")
        if set(frame.label) != {0, 1} or (frame[NUMERIC] < 0).any().any():
            raise ValueError("Expected binary labels and nonnegative flow measurements.")
    train_signature = pd.util.hash_pandas_object(train[FEATURES], index=False)
    test_signature = pd.util.hash_pandas_object(test[FEATURES], index=False)
    seen = test_signature.isin(train_signature)
    splitter = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    fit_idx, val_idx = next(splitter.split(train, train.label, groups=train_signature))
    fit, validation = train.iloc[fit_idx], train.iloc[val_idx]
    rows = []
    fig, ax = plt.subplots(figsize=(6, 3.2), layout="constrained")
    models = {
        "Logistic regression": LogisticRegression(max_iter=1000),
        "Random forest": RandomForestClassifier(n_estimators=120, max_depth=16,
                                               min_samples_leaf=8, n_jobs=-1,
                                               random_state=SEED),
    }
        for name, estimator in models.items():
        preprocess = ColumnTransformer([
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
            ("num", make_pipeline(
                FunctionTransformer(np.log1p), StandardScaler()
            ), NUMERIC),
        ])
        model = make_pipeline(preprocess, estimator)
        model.fit(fit[FEATURES], fit.label)
        rows.append(dict(model=name, split="Validation", **evaluate(model, validation)))

        model.fit(train[FEATURES], train.label)
        rows.append(dict(model=name, split="Test", **evaluate(model, test)))
        rows.append(dict(
            model=name,
            split="Unseen vector",
            **evaluate(model, test.loc[~seen]),
        ))
        PrecisionRecallDisplay.from_predictions(
            test.label,
            model.predict_proba(test[FEATURES])[:, 1],
            name=name,
            ax=ax,
        )
        models[name] = model

    metrics = pd.DataFrame(rows)
    metrics.to_csv(args.output / "metrics.csv", index=False)
    plot_test_results(metrics, args.output)
        preprocess = ColumnTransformer([
            ("cat", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
            ("num", make_pipeline(FunctionTransformer(np.log1p), StandardScaler()), NUMERIC),
        ])
        model = make_pipeline(preprocess, estimator)
        model.fit(fit[FEATURES], fit.label)
        rows.append(dict(model=name, split="Validation", **evaluate(model, validation)))
        model.fit(train[FEATURES], train.label)
        rows.append(dict(model=name, split="Test", **evaluate(model, test)))
        rows.append(dict(model=name, split="Unseen vector", **evaluate(model, test.loc[~seen])))
        PrecisionRecallDisplay.from_predictions(test.label, model.predict_proba(test[FEATURES])[:, 1],
                                                name=name, ax=ax)
        models[name] = model
    metrics = pd.DataFrame(rows)
    metrics.to_csv(args.output / "metrics.csv", index=False)
        metrics = pd.DataFrame(rows)
    metrics.to_csv(args.output / "metrics.csv", index=False)
        plot_test_results(metrics, args.output)
    selected = metrics[metrics.split == "Validation"].sort_values("ap", ascending=False).iloc[0].model
    joblib.dump(models[selected], args.output / "selected_model.joblib", compress=3)
    ax.axhline(test.label.mean(), color="gray", linestyle=":", label="Test prevalence")
    ax.legend(loc="lower left", fontsize=8)
    fig.savefig(args.output / "pr.png", dpi=160)
    plt.close(fig)

    counts = train.proto.value_counts().head(5)
    rates = train.groupby("proto").label.mean().loc[counts.index]
    fig, axes = plt.subplots(1, 3, figsize=(13, 3.4), layout="constrained")
    axes[0].hist(np.log1p(train.dur), bins=32, color="#126B72")
    axes[0].set(xlabel="log(1 + duration in seconds)", ylabel="Training flows",
                title="Flow duration")
    axes[1].bar(rates.index, rates * 100, color="#126B72")
    axes[1].set(ylabel="Malicious flows (%)", ylim=(0, 108), title="Five most frequent protocols")
    for index, (rate, count) in enumerate(zip(rates, counts)):
        axes[1].text(index, rate * 100 + 2, f"{count:,}", ha="center", fontsize=8)
    sample = train[train.proto.isin(["tcp", "udp"])].sample(n=3500, random_state=SEED)
    for offset, (proto, data) in enumerate(sample.groupby("proto")):
        for label, group in data.groupby("label"):
            axes[2].scatter(np.log1p(group.dur), np.log1p(group.sbytes), s=8, alpha=0.22,
                            marker=["o", "^"][offset], color=["#126B72", "#C15B30"][label],
                            label=f"{proto} / {['benign', 'malicious'][label]}")
    axes[2].set(xlabel="log(1 + duration in seconds)", ylabel="log(1 + source bytes)",
                title="Duration and bytes by protocol and class")
    axes[2].legend(fontsize=7)
    fig.savefig(args.output / "eda.png", dpi=180)
    for index, ax in enumerate(axes):
        fig.savefig(args.output / f"eda{index}.png", dpi=170,
                    bbox_inches=ax.get_tightbbox(fig.canvas.get_renderer()).transformed(
                        fig.dpi_scale_trans.inverted()).expanded(1.04, 1.06))
    plt.close(fig)
    print(metrics.to_string(index=False))
    print("Selected:", selected)
    print("Rows and positive counts:", [(len(df), int(df.label.sum())) for df in (fit, validation, train, test)])
    print("Top protocol counts:", counts.to_dict())
    print("Protocol positive shares:", rates.to_dict())
    print("Median duration:", train.dur.median())
    print("Test rows with a matching seven-feature vector in train:", seen.sum())

if __name__ == "__main__":
    main()
