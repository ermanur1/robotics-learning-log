# Heart Disease Prediction

Predicting cardiovascular disease from routine patient records with four machine-learning models, then serving the best one in a web app.

Project 3 (Predicting Heart Disease Using Machine Learning), Introduction to Machine Learning (EMEg5104), AASTU · Ermias Nursefa

## Result

**Gradient Boosting** is the final model. On 13,709 unseen test patients it reaches **AUC 0.806**, and with its decision threshold lowered to 0.379 it catches **80.5%** of patients who have the disease.

| Model | CV AUC (5-fold) | Test AUC | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|---|---|
| **Gradient Boosting** | **0.7996** ± 0.0046 | 0.8060 | **0.7405** | 0.7624 | 0.6908 | 0.7249 |
| Random Forest | 0.7986 ± 0.0048 | **0.8064** | 0.7396 | **0.7751** | 0.6673 | 0.7172 |
| Neural Network (MLP) | 0.7987 ± 0.0048 | 0.8052 | 0.7385 | 0.7513 | **0.7047** | **0.7273** |
| Logistic Regression | 0.7903 ± 0.0046 | 0.7972 | 0.7328 | 0.7582 | 0.6754 | 0.7144 |

Test scores use the default threshold of 0.5. The top three models are within 0.001 AUC of each other, smaller than the fold-to-fold spread, so they are effectively tied. Full tables: [`results/`](results/).

![ROC curves](images/roc_curves.png)

### Tuning the threshold for screening

Missing a sick patient is worse than a false alarm, so each model's threshold was lowered until it caught at least 80% of sick patients. The threshold was chosen on out-of-fold predictions from the training set, so the test set stayed unseen. At the same recall, Gradient Boosting raises the fewest false alarms:

| Model | Threshold | Precision | Recall | Accuracy | F1 |
|---|---|---|---|---|---|
| **Gradient Boosting** | 0.379 | **0.691** | 0.805 | **0.725** | **0.744** |
| Random Forest | 0.386 | 0.683 | 0.814 | 0.721 | 0.743 |
| Logistic Regression | 0.397 | 0.678 | 0.810 | 0.716 | 0.738 |
| Neural Network | 0.390 | 0.676 | 0.819 | 0.716 | 0.741 |

For Gradient Boosting, moving from 0.5 to 0.379 catches about 775 more of the 6,783 sick test patients, at the cost of about 980 more false alarms.

![Confusion matrices](images/confusion_matrices.png)

## Data Source

[Cardiovascular Disease dataset](https://www.kaggle.com/datasets/sulianova/cardiovascular-disease-dataset) on Kaggle (sulianova): 70,000 patient records, 11 features and the target `cardio` (1 = disease). It was chosen over the suggested UCI Cleveland dataset (303 patients) because it contains every feature the project asks for: age, gender, cholesterol, blood pressure and physical activity.

| Feature | Description |
|---|---|
| age | Age (stored in days in the raw file) |
| gender | 1 = female, 2 = male in the raw file |
| height, weight | cm, kg |
| ap_hi, ap_lo | Systolic and diastolic blood pressure (mmHg) |
| cholesterol, gluc | 1 = normal, 2 = above normal, 3 = well above normal |
| smoke, alco, active | Self-reported, 0/1 |

The classes are balanced: 50.0% disease, 50.0% no disease. The file has no missing values; its data-quality problems are invalid values, handled below.

## Preprocessing

| Step | Change | Why |
|---|---|---|
| 1 | Dropped `id` | Row number, not a feature |
| 2 | Removed **24** duplicate rows | The same patient could otherwise land in both train and test |
| 3 | Converted `age` from days to years | Readable units; 18,393 days ≈ 50.4 years |
| 4 | Recoded `gender` to 0 = female, 1 = male | Group 2 is taller on average (170 vs 161 cm), so 2 = male |
| 5 | Removed **1,392** rows with impossible values | Systolic outside 80–250, diastolic outside 40–160, diastolic ≥ systolic, height outside 120–220 cm, weight outside 30–200 kg |
| 6 | Replaced `height` and `weight` with **BMI** | One meaningful measure instead of two |
| 7 | Removed **43** rows with BMI outside 15–60 | Height and weight each passed, but the combination was impossible |

In total 1,459 rows (2.1%) were removed, leaving **68,541 patients**. The raw blood pressure columns held typing errors such as 16,020 and −150:

| | Before | After |
|---|---|---|
| ap_hi range | −150 to 16,020 | 80 to 240 |
| ap_hi std | 154.0 | 16.7 |
| ap_lo range | −70 to 11,000 | 40 to 160 |
| ap_lo std | 188.5 | 9.4 |

For modelling, the data was split 80/20 with stratification (54,832 train, 13,709 test). A `ColumnTransformer` scales age, blood pressure and BMI, one-hot encodes cholesterol and glucose, and passes the binary features through. It sits inside each model's pipeline, so during cross-validation it is refit on every training fold and nothing leaks from the validation fold.

## Exploratory Analysis

![Boxplots by disease status](images/boxplots.png)

![Disease rate by category](images/category_rates.png)

- **Blood pressure separates the groups best.** Median systolic pressure is 120 for healthy patients and about 130 for patients with disease; correlation with the target is 0.43.
- **Cholesterol shows a clear dose effect:** about 44% of patients at level 1 have the disease, 60% at level 2 and 76% at level 3.
- Age (0.24), cholesterol (0.22) and BMI (0.19) follow. Gender has no effect.
- Smokers and drinkers show slightly *lower* disease rates. This is most likely self-reporting bias and confounding (smokers here are mostly men), not a protective effect.
- Readings cluster at round numbers (120/80, 130, 140) because blood pressure is usually recorded to the nearest 10.

![Correlation matrix](images/correlation.png)

## Models

All four models share the same preprocessing pipeline and are tuned with `RandomizedSearchCV` (up to 8 settings each) on **stratified 5-fold cross-validation**, scored by ROC-AUC.

| Model | Implementation | Best settings |
|---|---|---|
| Logistic Regression | `LogisticRegression` | C = 1 |
| Random Forest | `RandomForestClassifier` | 200 trees, max depth 10, min 20 samples per leaf |
| Gradient Boosting | `HistGradientBoostingClassifier` | 400 rounds, max depth 3, learning rate 0.1 |
| Neural Network | `MLPClassifier` | 2 hidden layers (64, 32), ReLU, Adam, alpha 0.01, learning rate 0.01, early stopping |

The neural network converged within about 15 epochs; early stopping ended training at epoch 26 with no sign of overfitting.

![Neural network training](images/nn_learning_curve.png)

**Feature importance** (permutation importance on the test set): systolic blood pressure dominates, followed by age and cholesterol. Smoking, gender and alcohol contribute almost nothing.

![Feature importance](images/feature_importance.png)

## Web App

The last notebook cell ([`web_app_cell.py`](web_app_cell.py)) launches a Gradio app with a public link. It takes a patient's details, shows the Gradient Boosting verdict (low risk, early warning or high risk) with the predictions of all four models, gives suggestions based on the inputs (blood pressure, BMI, cholesterol, glucose, smoking, activity), and keeps a history of every prediction in a CSV file on Google Drive.

The app is a student project and not a medical diagnosis.

## How to Run

Open [`HeartDisease.ipynb`](HeartDisease.ipynb) in Google Colab and choose **Runtime → Run all** (about 10 minutes on a CPU). It mounts your own Google Drive, downloads the dataset from Kaggle with `kagglehub`, and saves figures, results and models to `MyDrive/heart_project/`. No GPU is needed.

## Limitations

- Accuracy tops out around 73–74%: the features are basic measurements and self-reported habits, with no ECG or stress-test results.
- Patients are 30–65 years old, so predictions outside that range are unreliable.
- Smoking, alcohol and activity are self-reported and probably under-reported.

## Credits

- **Dataset:** [Cardiovascular Disease dataset](https://www.kaggle.com/datasets/sulianova/cardiovascular-disease-dataset) by Svetlana Ulianova (sulianova), published on [Kaggle](https://www.kaggle.com/). All patient data in this project comes from this dataset.
- **Libraries:** [scikit-learn](https://scikit-learn.org/), [pandas](https://pandas.pydata.org/), [NumPy](https://numpy.org/), [Matplotlib](https://matplotlib.org/), [seaborn](https://seaborn.pydata.org/), [Gradio](https://www.gradio.app/) and [kagglehub](https://github.com/Kaggle/kagglehub).
- **Course:** Introduction to Machine Learning (EMEg5104), Addis Ababa Science and Technology University (AASTU).

## Files

| Path | Content |
|---|---|
| [`HeartDisease.ipynb`](HeartDisease.ipynb) | Full pipeline: loading, cleaning, EDA, training, evaluation, threshold tuning, web app |
| [`web_app_cell.py`](web_app_cell.py) | The web app cell on its own |
| [`results/`](results/) | Cross-validation, test and threshold result tables |
| [`images/`](images/) | Figures from the notebook |
| [`requirements.txt`](requirements.txt) | Python packages |
