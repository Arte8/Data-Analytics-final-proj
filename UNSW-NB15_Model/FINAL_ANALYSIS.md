# UNSW-NB15 Flow Classification: Final Analysis

## Dataset and class distributions

This analysis uses the UNSW-NB15 benchmark split included with the project: 175,341 training records and 82,332 testing records. The target is `label` (`0` benign, `1` malicious). Models use seven flow features: `proto`, `state`, `dur`, `sbytes`, `dbytes`, `spkts`, and `dpkts`.

| Split | Benign | Malicious | Malicious share |
| --- | ---: | ---: | ---: |
| Training | 56,000 | 119,341 | 68.06% |
| Testing | 37,000 | 45,332 | 55.06% |

The testing split has 13.00 percentage points lower malicious prevalence than training. This prevalence shift matters when interpreting precision and the number of alerts.

The checksum difference is exclusively due to line endings. The checked-in LF files hash to `0ebd9eb06d53ae223fbe7948737985e851e00e9c20140508d653de4b1655fdd6` (training) and `7ec02e7e44d72bd265716b33fda0c7f2188b658e3a4ae1aa2c4b306134cd818c` (testing). Converting LF to CRLF in memory yields the previously documented hashes `bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa` and `734fe6642edf758f7c94d7d9149426b49d202fe8e7bf0bef47392489c3c0a559`, respectively. The dataset files were not modified.

## Statistical and EDA findings

- No missing cells were found in either dataset file. There were no repeated complete rows within either split.
- Repeated seven-feature vectors occur within both files: 92,812 training rows and 38,807 testing rows repeat an earlier vector in their respective split.
- Across splits, 74,809 training rows and 35,499 test rows share a seven-feature vector with the other split. The test overlap is 43.12% of test rows; no full rows matched across splits.
- The strongest absolute Pearson correlation among the numeric inputs is between `dbytes` and `dpkts` (`r = 0.972`). This is descriptive and indicates substantial overlap in information between these two measurements.
- `dbytes` has the largest label-wise median gap on the `log1p` scale: the benign median is 1,112 bytes and the malicious median is 0 bytes.
- TCP is the most frequent protocol in training; 51.07% of training TCP flows are malicious.
- Numeric features are strongly right-skewed. The training medians are 0.001582 seconds for duration, 430 source bytes, 164 destination bytes, 2 source packets, and 2 destination packets; means are much larger for byte and packet counts.

The EDA is descriptive of these files and does not establish causal relationships or future-traffic behavior.

## Methodology

Both classifiers use the same preprocessing: one-hot encode `proto` and `state`, transform numeric values with `log1p`, then standardize them. Validation uses the first fold from `StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)`, grouping identical seven-feature vectors so they stay together within that split. The fitting fold has 140,272 rows; validation has 35,069 rows.

Logistic Regression uses `max_iter=1000`. Random Forest uses 120 trees, `max_depth=16`, `min_samples_leaf=8`, `n_jobs=-1`, and `random_state=42`. Validation average precision selects the model. The original fixed 0.50 threshold is retained for benchmark metrics; alternate thresholds are selected from validation predictions only. Both models are then refitted on all training rows for held-out test evaluation.

## Logistic Regression vs Random Forest

The table reports threshold-based test metrics at the preserved 0.50 cutoff. AP is threshold-independent.

| Model | Validation AP | Test AP | Accuracy | Precision | Recall | F1 | Specificity | FPR |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Logistic Regression | 0.957013 | 0.871026 | 0.753729 | 0.708918 | 0.937770 | 0.807442 | 0.528243 | 0.471757 |
| Random Forest | 0.992476 | 0.974346 | 0.811191 | 0.745950 | 0.996448 | 0.853193 | 0.584216 | 0.415784 |

Random Forest was selected by validation AP. On the held-out test split it also has higher AP, accuracy, recall, F1, and specificity than Logistic Regression at 0.50. It produces fewer false positives and false negatives in absolute count, although the FPR remains high for operational alerting.

### Test confusion matrices and counts at 0.50

Rows are actual labels; columns are predicted labels. The saved notebook’s visualizations additionally show row-normalized percentages.

| Model | TN | FP | FN | TP |
| --- | ---: | ---: | ---: | ---: |
| Logistic Regression | 19,545 | 17,455 | 2,821 | 42,511 |
| Random Forest | 21,616 | 15,384 | 161 | 45,171 |

For Random Forest, the 0.50 cutoff detects 45,171 of 45,332 malicious test flows, while flagging 15,384 of 37,000 benign test flows. Its high recall therefore comes with a substantial false-positive workload.

## Seen vs unseen feature vectors

A test vector is “seen” if its complete seven-feature signature appears at least once in training. This is an exact-vector comparison, not a host- or time-independent evaluation. The tables below use threshold 0.50 for F1 and report AP over the scores.

| Model | Test subset | Rows | AP | Accuracy | Precision | Recall | F1 | Specificity | FPR |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Logistic Regression | Seen vector | 35,499 | 0.927410 | 0.914617 | 0.898426 | 0.999588 | 0.946311 | 0.655880 | 0.344120 |
| Logistic Regression | Unseen vector | 46,833 | 0.615617 | 0.631777 | 0.522557 | 0.848998 | 0.646930 | 0.488556 | 0.511444 |
| Random Forest | Seen vector | 35,499 | 0.998582 | 0.918646 | 0.902469 | 1.000000 | 0.948734 | 0.670921 | 0.329079 |
| Random Forest | Unseen vector | 46,833 | 0.902928 | 0.729742 | 0.596174 | 0.991348 | 0.744577 | 0.557256 | 0.442744 |

Both models perform better on seen vectors, especially in AP and precision, than on unseen vectors. Random Forest retains higher unseen-vector AP, recall, and F1, but its unseen-vector precision is 0.596174 and FPR is 0.442744. Because 43.12% of test rows are seen, full-test scores should not be treated as performance on wholly novel feature vectors.

## Validation-based threshold analysis

The following operating points are based solely on validation predictions. “Maximum F1” chooses the threshold with the highest validation F1; the other point uses the highest threshold that still reaches at least 95% validation recall.

| Model | Validation operating point | Threshold | Accuracy | Precision | Recall | F1 | Specificity | FPR |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Logistic Regression | Fixed benchmark | 0.5000 | 0.872623 | 0.871344 | 0.953664 | 0.910647 | 0.699911 | 0.300089 |
| Logistic Regression | Maximum F1 | 0.4366 | 0.8786 | 0.8689 | 0.9675 | 0.9156 | 0.6890 | 0.3110 |
| Logistic Regression | Recall at least 95% | 0.5122 | 0.8706 | 0.8714 | 0.9500 | 0.9090 | 0.7012 | 0.2988 |
| Random Forest | Fixed benchmark | 0.5000 | 0.933617 | 0.912647 | 0.997989 | 0.953412 | 0.796429 | 0.203571 |
| Random Forest | Maximum F1 | 0.5670 | 0.9411 | 0.9299 | 0.9880 | 0.9581 | 0.8412 | 0.1588 |
| Random Forest | Recall at least 95% | 0.6753 | 0.9350 | 0.9543 | 0.9500 | 0.9521 | 0.9029 | 0.0971 |

The maximum-F1 thresholds were then frozen and evaluated on test after refitting each model on all training rows. For Logistic Regression, threshold 0.4366 yields test accuracy 0.7571, precision 0.7068, recall 0.9551, F1 0.8124, specificity 0.5145, FPR 0.4855, with TN=19,036, FP=17,964, FN=2,035, TP=43,297. For Random Forest, threshold 0.5670 yields test accuracy 0.8331, precision 0.7729, recall 0.9870, F1 0.8669, specificity 0.6446, FPR 0.3554, with TN=23,851, FP=13,149, FN=591, TP=44,741. These are supplementary held-out evaluations; test data did not select the cutoffs, and the benchmark remains at 0.50.

## Operational security implications

A lower cutoff generally raises recall and also sends more benign flows for review. A false negative is a missed malicious flow; a false positive consumes analyst attention and can make more serious alerts harder to find. At the 0.50 benchmark, Random Forest flags 15,384 benign test flows, or 41.58% of the benign test rows. Its 0.50 precision is 0.745950, so roughly one in four flagged test flows is benign in this split.

Operational thresholds should reflect attack severity, analyst capacity, expected benign traffic volume, attack prevalence, and the cost of missed incidents. A seemingly modest FPR can still produce a large queue at high traffic volume. Maximum F1 is a comparison criterion, not a security policy. These results support using the scores for triage and investigation; automatic blocking would need separate validation of impact and failure behavior. A threshold selected on validation may also shift after refitting on all training data, as reflected by the separate test-at-selected-threshold results.

## Limitations and conclusions

- Results describe one UNSW-NB15 split and seven selected features, not future traffic or another network.
- Only the first of five grouped validation folds is used for model and threshold selection.
- Train and test share exact feature vectors for 35,499 test rows. The unseen-vector subset is informative but does not establish independence by host, time, campaign, or environment.
- Class prevalence differs between training and testing. Precision and alert burden may change with deployment prevalence even if score ranking is similar.
- Scores are not calibrated. The selected validation thresholds are transferred to models refitted on all training rows.
- The dataset and feature set do not provide a temporal or production evaluation, and the notebook does not measure analyst workload or the cost/severity of individual attack classes.

Within these limits, Random Forest is the stronger of the two models on validation AP and on the reported 0.50 test metrics, including a much higher test recall and lower false-negative count. Its test FPR of 0.415784 remains a serious operational constraint. The seen/unseen gap shows why the strong full-test AP should be supplemented by evaluation on temporally and operationally independent traffic before deployment.

## Recommended figures for a report or presentation

1. **Test confusion matrices at threshold 0.50**, side by side for the two models, with counts and actual-class row percentages. This makes the false-positive and false-negative trade-offs clear.
2. **Validation threshold curves**, with precision, recall, and F1 versus threshold for each model. Mark 0.50, validation maximum-F1, and validation 95%-recall thresholds; label clearly that thresholds were chosen using validation data only.
3. **Test ROC curves**, with the diagonal chance line and ROC AUC in each legend entry. Use this as a threshold-independent discrimination view, alongside PR.
4. **Test precision-recall curves**, marking test prevalence and AP. This is particularly useful for conveying precision and the likely alert yield across score cutoffs.
5. **Seen versus unseen test comparison**, preferably a grouped bar chart for AP and F1 at 0.50, with subset sizes in the labels. Annotate the 43.12% seen-vector share to make overlap visible.
6. **Class distributions by split**, showing benign and malicious counts or percentages for train and test. This contextualizes the prevalence change and the interpretation of precision.

For a short presentation, prioritize the confusion matrices, validation threshold curves, and seen-versus-unseen comparison. Pair any headline score with the threshold, split, class prevalence, and false-positive count.
