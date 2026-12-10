# Network Traffic Classification Using Machine Learning and the UNSW-NB15 Dataset

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![scikit-learn](https://img.shields.io/badge/scikit--learn-1.8-F7931E?logo=scikitlearn&logoColor=white)](https://scikit-learn.org/)
[![JupyterLab](https://img.shields.io/badge/JupyterLab-4.6-F37626?logo=jupyter&logoColor=white)](https://jupyter.org/)
[![Course](https://img.shields.io/badge/Humber%20Polytechnic-AIGC%205000-005A9C)](https://humber.ca/)

**Final Project – Fall 2026**  
**Humber Polytechnic · AIGC 5000 – Introduction to Data Analytics**

## 1. Project Overview

This project examines whether selected network-flow attributes can distinguish benign from malicious traffic in the UNSW-NB15 benchmark dataset. It compares Logistic Regression and Random Forest, evaluates their ranking and classification performance, and considers how threshold choices affect detection and false-alert volume.

The detailed, reproducible technical documentation is in [`UNSW-NB15_Model/README.md`](UNSW-NB15_Model/README.md). The full results and interpretation are available in [`UNSW-NB15_Model/FINAL_ANALYSIS.md`](UNSW-NB15_Model/FINAL_ANALYSIS.md).

## 2. Project Team

- Muharrem Kaya
- Artemio Lobrin

## 3. Problem Statement

Network intrusion detection requires identifying malicious activity within large volumes of flow records. A classifier may miss attacks or flag benign traffic for investigation. This project evaluates two supervised machine-learning approaches on the published UNSW-NB15 split, comparing detection performance and the associated false-positive trade-offs.

## 4. Project Objectives

- Validate and describe the provided training and testing data.
- Explore class distributions, numeric and categorical features, and exact feature-vector overlap.
- Train Logistic Regression and Random Forest with a shared preprocessing and validation procedure.
- Compare threshold-independent ranking metrics and threshold-based classification metrics.
- Analyze validation-selected operating thresholds without using test data for threshold selection.
- Discuss security, analyst-workload, and generalization implications.

## 5. Dataset Overview

The project uses the documented UNSW-NB15 split: **175,341 training records** and **82,332 testing records** (excluding headers). The target is `label`, where `0` denotes benign and `1` malicious. The model uses seven features: `proto`, `state`, `dur`, `sbytes`, `dbytes`, `spkts`, and `dpkts`.

| Split | Benign | Malicious | Malicious share |
| --- | ---: | ---: | ---: |
| Training | 56,000 | 119,341 | 68.06% |
| Testing | 37,000 | 45,332 | 55.06% |

The test split has 13 percentage points lower malicious prevalence than training. In addition, **35,499 test rows (43.12%)** share an exact seven-feature vector with at least one training row. The checksum discrepancy is exclusively due to LF versus CRLF line endings: in-memory CRLF normalization reproduces the previously documented hashes. The CSV files are unchanged; details are in the [technical README](UNSW-NB15_Model/README.md).

The official dataset description and published split sizes are available from the [UNSW-NB15 project page](https://research.unsw.edu.au/projects/unsw-nb15-dataset).

## 6. Research Methodology

The numeric features are transformed with `log1p` and standardized. `proto` and `state` are one-hot encoded, with unseen categories ignored. The first fold of `StratifiedGroupKFold` (five folds, shuffle enabled, seed 42) provides the fitting and validation partitions; identical feature vectors remain together within this validation split.

Validation average precision (AP) selects between the two models. Models are refitted on all training rows for held-out test reporting. The original benchmark cutoff remains **0.50**. Separate maximum-F1 and 95%-recall operating points are selected using validation predictions only; test data is used only to evaluate the frozen choices.

## 7. Exploratory Data Analysis

The notebook reports no missing cells and no repeated full rows within either split. Numeric flow attributes are strongly right-skewed. The strongest absolute Pearson correlation between numeric inputs is `dbytes` and `dpkts` (`r = 0.972`). `dbytes` has the largest label-wise median separation on the `log1p` scale (benign median 1,112; malicious median 0). TCP is the most frequent training protocol, with a 51.07% malicious share among training TCP flows.

These are descriptive observations from this dataset split, not causal findings or evidence of future-traffic performance.

## 8. Machine Learning Models

| Model | Configuration |
| --- | --- |
| Logistic Regression | `max_iter=1000` |
| Random Forest | 120 trees; `max_depth=16`; `min_samples_leaf=8`; `random_state=42`; all available CPU cores |

Both models use the same feature set, preprocessing, and grouped validation split. No hyperparameter search is reported.

## 9. Key Results

The following are executed-notebook results. Threshold-based metrics and confusion counts use the preserved **0.50** benchmark cutoff; AP summarizes ranking across thresholds.

| Model | Validation AP | Test AP | Accuracy | Precision | Recall | F1 | Specificity | FPR | TN | FP | FN | TP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Logistic Regression | 0.957013 | 0.871026 | 0.753729 | 0.708918 | 0.937770 | 0.807442 | 0.528243 | 0.471757 | 19,545 | 17,455 | 2,821 | 42,511 |
| Random Forest | 0.992476 | 0.974346 | 0.811191 | 0.745950 | 0.996448 | 0.853193 | 0.584216 | 0.415784 | 21,616 | 15,384 | 161 | 45,171 |

Random Forest was selected by validation AP. At 0.50 it has higher test AP, recall, F1, and specificity, with fewer false positives and false negatives than Logistic Regression. Its FPR is still 41.58%: 15,384 of 37,000 benign test flows are flagged.

## 10. Performance Visualizations

The repository includes these existing figures:

**Exploratory data analysis.** Duration distribution, common protocols, and a sampled duration/bytes view by protocol and label.

![Training-set EDA charts](UNSW-NB15_Model/results/eda.png)

**Test precision-recall curves.** The dotted line marks test prevalence; AP values are shown in the legend.

![Precision-recall curves for Logistic Regression and Random Forest](UNSW-NB15_Model/results/pr.png)

**Test model comparison and Random Forest confusion matrix.** This figure summarizes test AP and FPR and shows the Random Forest confusion counts at 0.50.

![Held-out test comparison and Random Forest confusion matrix](UNSW-NB15_Model/results/test_results.png)

The executed notebook also contains both models’ confusion matrices, ROC and precision-recall curves, and validation-only threshold curves.

## 11. Technology Stack

- Python 3.12
- pandas and NumPy for tabular data handling
- scikit-learn for preprocessing, model fitting, validation, and metrics
- Matplotlib for charts
- JupyterLab, IPython kernel, and nbconvert for interactive and command-line notebook execution
- joblib for the standalone script’s serialized model artifact

Dependency versions are pinned in [`UNSW-NB15_Model/requirements.txt`](UNSW-NB15_Model/requirements.txt).

## 12. Repository Structure

```text
.
├── README.md
├── deliverables/                # Submission copies of the report, notebook, and project README
└── UNSW-NB15_Model/
    ├── README.md                 # Detailed setup and technical documentation
    ├── FINAL_ANALYSIS.md         # Full results and interpretation
    ├── unsw_model.ipynb          # EDA, evaluation, and saved notebook outputs
    ├── unsw_model.py             # Standalone training and evaluation script
    ├── requirements.txt          # Pinned Python dependencies
    ├── benchmark-data/           # UNSW-NB15 training and testing CSVs
    └── results/                  # Primary and preserved rerun metrics, charts, and model artifacts
```

## 13. Getting Started

Use Python 3.12. From the repository root:

```bash
cd UNSW-NB15_Model
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m ipykernel install --user --name unsw-nb15-py312 --display-name "Python 3.12 (UNSW-NB15)"
```

Open the notebook interactively:

```bash
jupyter lab unsw_model.ipynb
```

Select the **Python 3.12 (UNSW-NB15)** kernel. To execute all cells and save outputs into the notebook:

```bash
jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.kernel_name=unsw-nb15-py312 unsw_model.ipynb
```

The notebook reads `benchmark-data/` first and falls back to `data/`. To run the standalone script instead, use `python unsw_model.py benchmark-data`; it writes its outputs under `results/`. See the [detailed technical README](UNSW-NB15_Model/README.md) for dataset mapping, checksums, and implementation details.

## 14. Limitations and Future Improvements

The results apply to one published benchmark split and seven selected features. Only one of five grouped validation folds is used for model and threshold selection. Exact feature-vector overlap between training and test limits claims about novel traffic; the unseen-vector comparison is a targeted check, not a host-, time-, campaign-, or environment-independent evaluation. Class prevalence differs between the two splits, model scores are not calibrated, and the selected validation threshold may shift after refitting on all training rows.

Future work should add temporal and environment-specific evaluation, assess calibration and drift, quantify alert volume against analyst capacity, and examine performance by attack category and operating context. Any deployed threshold should be evaluated against the relative costs of missed attacks and false alerts.

## 15. Conclusion

On the reported split, Random Forest is the stronger of the two evaluated models by validation AP and by the 0.50 test results. Its high test recall is accompanied by a substantial false-positive rate, so ranking performance alone is not enough to establish operational suitability. The feature-vector overlap and split prevalence change further limit generalization claims. Independent, temporal, and operational validation is needed before deployment.

## 16. References

1. Moustafa, N., & Slay, J. (2015). “UNSW-NB15: a comprehensive data set for network intrusion detection systems (UNSW-NB15 network data set).” *Military Communications and Information Systems Conference (MilCIS)*. See the [official UNSW-NB15 dataset page](https://research.unsw.edu.au/projects/unsw-nb15-dataset).
2. Moustafa, N., & Slay, J. (2016). “The evaluation of Network Anomaly Detection Systems: Statistical analysis of the UNSW-NB15 dataset and the comparison with the KDD99 dataset.” *Information Security Journal: A Global Perspective*.
3. scikit-learn documentation: [scikit-learn.org](https://scikit-learn.org/).
4. Project implementation and executed analysis: [`unsw_model.py`](UNSW-NB15_Model/unsw_model.py), [`unsw_model.ipynb`](UNSW-NB15_Model/unsw_model.ipynb), and [`FINAL_ANALYSIS.md`](UNSW-NB15_Model/FINAL_ANALYSIS.md).
