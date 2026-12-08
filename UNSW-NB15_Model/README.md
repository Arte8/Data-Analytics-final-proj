# UNSW-NB15 flow classification
Reproduce the analysis with Python 3.12 and the included requirements.

1. Create an environment and install with `python -m pip install -r requirements.txt`.
2. Obtain the benchmark CSVs from https://research.unsw.edu.au/projects/unsw-nb15-dataset. Use row counts, excluding the header, to match the study split. Save the 175,341-row file as `data/UNSW_NB15_training-set.csv` and the 82,332-row file as `data/UNSW_NB15_testing-set.csv`.
3. Run `python unsw_model.py data`. It writes metrics, charts and a fitted pipeline under `results/`.

The run used CSVs from https://github.com/jamshaid120/UNSW_NB15-Complete-dataset. The mirror's original filenames have the opposite mapping to the counts on UNSW's documentation. The study follows the documented counts. SHA-256 checksums of the files used:

| Rows | SHA-256 |
| --- | --- |
| 175,341 | bec7dd5ec88dc2a0ccc7a07879d338395ed7421750f675fd0339e07dfe0648fa |
| 82,332 | 734fe6642edf758f7c94d7d9149426b49d202fe8e7bf0bef47392489c3c0a559 |

Load the fitted pipeline with `joblib.load("results/selected_model.joblib")` in the pinned environment. Pass a pandas DataFrame with `proto,state,dur,sbytes,dbytes,spkts,dpkts`. Use the second column of `predict_proba` for the malicious-class score and a cutoff of 0.50 for the classification reported here.
