# UNSW-NB15 Flow Classification

This project trains and evaluates Logistic Regression and Random Forest classifiers for benign versus malicious network flows. The notebook reproduces the project analysis with Python 3.12. Its benchmark model metrics use a fixed probability threshold of 0.50; a separate threshold analysis chooses candidate cutoffs using validation data only.

## Dataset

The notebook uses the documented UNSW-NB15 training and testing partitions: 175,341 training records and 82,332 testing records, excluding headers. The official [UNSW-NB15 dataset page](https://research.unsw.edu.au/projects/unsw-nb15-dataset) describes the dataset and its published split sizes. The repository's `benchmark-data/` directory contains the CSVs; the notebook also accepts the same filenames in `data/`.

The seven model inputs are `proto`, `state`, `dur`, `sbytes`, `dbytes`, `spkts`, and `dpkts`. `label` is the target (`0` benign, `1` malicious). The notebook validates the expected row counts and checks selected fields for missing values, binary labels, and nonnegative numeric values. In this split, malicious prevalence is 68.06% in training and 55.06% in testing.

### Dataset filename and checksum note

The project previously recorded checksums for CSVs obtained from the [UNSW-NB15 mirror](https://github.com/jamshaid120/UNSW_NB15-Complete-dataset). That mirror's original filenames do not map to the documented split sizes, so files are assigned to training and testing by record count. The currently checked-in CSVs have the expected counts, but their SHA-256 values differ from those previously recorded:

| Split | File in this checkout | Records | Current SHA-256 | Previously recorded SHA-256 |
| --- | --- | ---: | --- | --- |
| Training | `UNSW_NB15_training-set.csv` | 175,341 | `0ebd9eb06d53ae223fbe7948737985e851e00e9c20140508d653de4b1655fdd6` | `bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa` |
| Testing | `UNSW_NB15_testing-set.csv` | 82,332 | `7ec02e7e44d72bd265716b33fda0c7f2188b658e3a4ae1aa2c4b306134cd818c` | `734fe6642edf758f7c94d7d9149426b49d202fe8e7bf0bef47392489c3c0a559` |

The discrepancy is explained exclusively by line endings: the checked-in CSVs use LF, and replacing LF with CRLF in memory produces the previously recorded SHA-256 exactly. The normalized files are not written back; the dataset files remain unchanged. The documented row counts identify the split mapping used in this project.

## Installation

Use Python 3.12. From this directory:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

The requirements include the model libraries and the JupyterLab, IPython kernel, and `nbconvert` packages needed to open and execute the notebook.

## Run the notebook

From `UNSW-NB15_Model/`, register the environment as a Jupyter kernel and open the notebook:

```bash
python -m ipykernel install --user --name unsw-nb15-py312 --display-name "Python 3.12 (UNSW-NB15)"
jupyter lab unsw_model.ipynb
```

Select **Python 3.12 (UNSW-NB15)** as the notebook kernel. To execute every cell and write the results back into the notebook from the command line, run:

```bash
jupyter nbconvert --to notebook --execute --inplace \
  --ExecutePreprocessor.kernel_name=unsw-nb15-py312 unsw_model.ipynb
```

The notebook checks that it is running on Python 3.12. It searches `benchmark-data/` first and then `data/`. Execution saves charts and tables in `unsw_model.ipynb`; it does not write model artifacts. To run the original script, use `python unsw_model.py benchmark-data`; that script writes its artifacts under `results/`.

## Methodology

- The five numeric inputs are transformed with `log1p` and standardized. `proto` and `state` are one-hot encoded, with unseen categories ignored.
- The first split from `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)` supplies the fit and validation sets. Identical seven-feature vectors are kept together within that split.
- Logistic Regression uses `max_iter=1000`. Random Forest uses 120 trees, `max_depth=16`, `min_samples_leaf=8`, `n_jobs=-1`, and `random_state=42`.
- Validation average precision selects the model. Each model is then refitted on all training records for held-out testing.
- The reported benchmark metrics use threshold 0.50. The notebook reports accuracy, precision, recall, F1, specificity, false-positive rate (FPR), average precision (AP), and confusion matrices, with test-set ROC and precision-recall curves.
- Threshold candidates are selected from validation predictions only: a maximum-F1 cutoff and a cutoff meeting at least 95% validation recall. Their held-out test performance is then reported without changing those cutoffs. Test labels are not used for threshold selection.

## Verified results

The following results are from the executed notebook on the included split. The benchmark table uses threshold 0.50 throughout. Validation AP is shown to document model selection; the test metrics are held out.

| Model | Validation AP | Test AP | Accuracy | Precision | Recall | F1 | Specificity | FPR | TN | FP | FN | TP |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Logistic Regression | 0.9570 | 0.8710 | 0.7537 | 0.7089 | 0.9378 | 0.8074 | 0.5282 | 0.4718 | 19,545 | 17,455 | 2,821 | 42,511 |
| Random Forest | 0.9925 | 0.9743 | 0.8112 | 0.7460 | 0.9964 | 0.8532 | 0.5842 | 0.4158 | 21,616 | 15,384 | 161 | 45,171 |

Random Forest was selected by validation AP. At threshold 0.50, it has higher test AP, recall, F1, and specificity than Logistic Regression, with fewer false positives and false negatives. Its test FPR is still 41.58%, corresponding to 15,384 benign test flows flagged; at production traffic volumes, even a smaller FPR can create substantial review work.

### Seen and unseen feature vectors

A test row is “seen” when its complete seven-feature vector appears at least once in training. This describes exact feature-vector overlap only.

| Model | Seen test rows (n=35,499): AP / F1 | Unseen test rows (n=46,833): AP / F1 |
| --- | ---: | ---: |
| Logistic Regression | 0.9274 / 0.9463 | 0.6156 / 0.6469 |
| Random Forest | 0.9986 / 0.9487 | 0.9029 / 0.7446 |

These figures use the 0.50 benchmark cutoff for F1. In total, 43.12% of test flows have a feature vector also present in training.

### Validation-only threshold analysis

Thresholds below were chosen on validation predictions. The maximum-F1 criterion and a high-recall operating point are shown for each model. The validation-recall target is at least 95%; it is not a target chosen from the test results.

| Model | Operating point | Validation threshold | Validation precision | Validation recall | Validation F1 | Validation FPR |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Logistic Regression | Maximum F1 | 0.4366 | 0.8689 | 0.9675 | 0.9156 | 0.3110 |
| Logistic Regression | Recall at least 95% | 0.5122 | 0.8714 | 0.9500 | 0.9090 | 0.2988 |
| Random Forest | Maximum F1 | 0.5670 | 0.9299 | 0.9880 | 0.9581 | 0.1588 |
| Random Forest | Recall at least 95% | 0.6753 | 0.9543 | 0.9500 | 0.9521 | 0.0971 |

As a separate held-out evaluation, the maximum-F1 validation thresholds produce test F1 of 0.8124 for Logistic Regression and 0.8669 for Random Forest. At those frozen cutoffs, the test FPRs are 48.55% and 35.54%, respectively. The benchmark results above remain at threshold 0.50.

## Security implications and limitations

Lowering a threshold can catch more malicious flows while increasing the number of benign flows sent for review. False negatives are missed malicious flows; false positives consume analyst capacity and can obscure more serious incidents. FPR should be considered together with the number of benign flows, precision, attack prevalence, and the cost of missed attacks. A cutoff that maximizes F1 is a comparison point, not a universal operational policy. Use these scores to support triage; validate alert capacity and consequences before using them for automatic blocking.

Results are specific to this benchmark split and seven flow features. The 43.12% exact feature-vector overlap between training and test means the full test score is not a measure of performance on wholly novel traffic. The unseen-vector subset is useful as a targeted check, but it does not guarantee independence by host, time, campaign, or environment. Only one of five grouped validation folds is used for model and threshold selection. The models are not calibrated, the threshold is transferred from a validation fit to models refitted on all training data, and the data does not measure performance on future network traffic or under changing attack prevalence. Production use would need temporal and environment-specific validation, calibration and drift monitoring, and an alert-cost assessment.
