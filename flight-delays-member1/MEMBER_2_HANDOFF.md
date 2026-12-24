# Handoff: Member 2 to Members 3 and 4

The data are cleaned, encoded, split 80/20 and saved in HDFS. You only need to
load the training and test sets and train your model. Full statistics are in
`results/preprocessing_results.md`.

## 1. Required software

- Docker Desktop, with at least 6 GB of memory available to Docker
  (Settings > Resources). Spark uses up to about 3.5 GB.
- The dataset files `flights.csv`, `airlines.csv` and `airports.csv` in the
  `data` folder (see Member 1's `HANDOFF.md`).
- You do not need Python, Java or Spark on your own computer. Everything runs
  in the containers.

| Container | Image | Purpose |
|---|---|---|
| namenode, datanode | apache/hadoop:3.3.6 | HDFS storage (Member 1) |
| spark | built from `spark/Dockerfile` (apache/spark:3.5.3-python3 + numpy 1.24.4) | Spark 3.5.3, PySpark, MLlib |

## 2. Setup commands

Run these from the project folder in **PowerShell**. In Git Bash, first run
`export MSYS_NO_PATHCONV=1`; otherwise paths such as `/flight-delays/raw` are
changed into Windows paths.

```bash
# 1. Start HDFS and Spark (the first run builds the Spark image)
docker compose up -d --build

# 2. Upload the raw data to HDFS (only once; same as Member 1's handoff)
docker compose exec namenode hdfs dfs -mkdir -p /flight-delays/raw
docker compose exec namenode hdfs dfs -put -f /dataset/flights.csv /dataset/airlines.csv /dataset/airports.csv /flight-delays/raw/
docker compose exec namenode hdfs dfs -ls -h /flight-delays/raw
```

HDFS web UI: http://localhost:9871. The Spark UI is at http://localhost:4040
while a Spark job is running.

## 3. Run the preprocessing

```bash
docker compose exec spark spark-submit preprocessing.py
```

This takes about 5-6 minutes and creates:

- `hdfs://namenode:8020/flight-delays/processed/train` (Parquet)
- `hdfs://namenode:8020/flight-delays/processed/test` (Parquet)
- `hdfs://namenode:8020/flight-delays/processed/pipeline_model` (fitted pipeline)
- `results/preprocessing_results.md` (statistics)
- `results/october_airport_mapping.csv` (October airport code mapping)

Check the output:

```bash
docker compose exec namenode hdfs dfs -ls /flight-delays/processed
```

**The split is identical on every computer.** The script uses a fixed seed (42)
and a fixed number of partitions (12), so it produces the same split whatever
your number of CPU cores. This was tested: runs with 4 cores and 12 cores
produced exactly the same training and test rows. Check that your split
matches these counts:

| Set | Rows | delayed = 0 | delayed = 1 |
|---|---:|---:|---:|
| train | 4,571,740 | 3,720,561 | 851,179 |
| test | 1,142,266 | 930,008 | 212,258 |

## 4. Run your own script

Put your script in the project folder; the folder is mounted at `/app` in the
Spark container. Then run:

```bash
docker compose exec spark spark-submit your_script.py
```

## 5. Dataset schema

The training and test sets have the same 13 columns:

| Column | Type | Description |
|---|---|---|
| AIRLINE | string | Airline code, e.g. AA |
| ORIGIN_AIRPORT | string | Origin airport IATA code (October codes already converted) |
| DESTINATION_AIRPORT | string | Destination airport IATA code |
| MONTH | integer | 1-12 |
| DAY_OF_WEEK | integer | 1-7 |
| DEP_HOUR | integer | Scheduled departure hour, 0-23 (new feature) |
| DAY | integer | Day of month, 1-31 |
| SCHEDULED_DEPARTURE | integer | Scheduled departure time, HHMM (e.g. 1430) |
| SCHEDULED_ARRIVAL | integer | Scheduled arrival time, HHMM |
| SCHEDULED_TIME | double | Scheduled flight duration in minutes |
| DISTANCE | double | Distance in miles |
| **features** | vector | Encoded model input (sparse, length 712) |
| **delayed** | integer | Target: 1 = arrival delay of 15 min or more, 0 = otherwise |

The first 11 columns are the readable values of the features. They are only for
analysis; the model uses only `features`.

## 6. Input features and target

- **Features column:** `features`, built from 11 pre-departure features:
  - Categorical (StringIndexer + OneHotEncoder): AIRLINE, ORIGIN_AIRPORT,
    DESTINATION_AIRPORT, MONTH, DAY_OF_WEEK, DEP_HOUR
  - Numeric (median Imputer): DAY, SCHEDULED_DEPARTURE, SCHEDULED_ARRIVAL,
    SCHEDULED_TIME, DISTANCE
- **Target column:** `delayed` (integer 0/1). 18.61% of flights are delayed.
- No information known only after departure is included, so there is no
  data leakage.

## 7. Example PySpark code for loading the data

```python
from pyspark.sql import SparkSession
from pyspark.ml import PipelineModel

spark = SparkSession.builder.appName("Member3-LogisticRegression").getOrCreate()

PROCESSED = "hdfs://namenode:8020/flight-delays/processed"
train = spark.read.parquet(PROCESSED + "/train")
test = spark.read.parquet(PROCESSED + "/test")

print("Train:", train.count(), " Test:", test.count())   # 4571740 and 1142266
train.groupBy("delayed").count().show()
train.select("features", "delayed").show(3, truncate=80)

# Use featuresCol="features" and labelCol="delayed" in your model, e.g.
# LogisticRegression(featuresCol="features", labelCol="delayed")
# DecisionTreeClassifier(featuresCol="features", labelCol="delayed")

# Optional: the names of the 712 vector positions (for coefficients or
# feature importances)
attrs = train.schema["features"].metadata["ml_attr"]["attrs"]
names = [a["name"] for a in sorted((a for group in attrs.values() for a in group),
                                   key=lambda a: a["idx"])]
print(names[:5])

# Optional: the fitted preprocessing pipeline, to encode new raw flights the
# same way (input needs the 11 readable feature columns listed above)
pipeline_model = PipelineModel.load(PROCESSED + "/pipeline_model")
```

`train.cache()` speeds up training, because the algorithms read the data many
times.

## 8. Important rules for Members 3 and 4

1. **Use the saved split.** Load `processed/train` and `processed/test`. Do not
   split the data again and do not rerun `randomSplit`.
2. **Use the test set only for the final evaluation.** For tuning (for example
   `regParam` or `maxDepth`), split the training set or use `CrossValidator` or
   `TrainValidationSplit` on the training set only.
3. **Do not refit the preprocessing pipeline.** The `features` column is ready
   to use.
4. **Use the same evaluation metrics for both models**, computed on the same
   test set, so the results can be compared:
   - Accuracy
   - Precision, recall and F1 score for the delayed class (`delayed = 1`)
   - Area under the ROC curve (AUC-ROC) and area under the precision-recall
     curve (AUC-PR)
   - Confusion matrix

   In Spark: `BinaryClassificationEvaluator(labelCol="delayed",
   metricName="areaUnderROC")` (and `"areaUnderPR"`), and
   `MulticlassClassificationEvaluator(labelCol="delayed", ...)` with
   `metricName="accuracy"`, or `"precisionByLabel"`, `"recallByLabel"` or
   `"fMeasureByLabel"` with `metricLabel=1.0`.
5. **Do not rely on accuracy alone.** The classes are imbalanced: a model that
   always predicts "on time" already reaches 81.42% accuracy on the test set
   (930,008 / 1,142,266). Report recall and F1 for the delayed class. If you
   use class weights (`weightCol`, which both models support), compute them
   from the training set only, and both of you should use the same approach.
6. No feature scaling is needed. `LogisticRegression` standardizes internally
   by default (`standardization=True`), and decision trees do not depend on
   scale.
7. Heads-up for the decision tree: in a quick format check (1% sample,
   `maxDepth=2`), every leaf predicted "on time", so Spark merged the tree into
   a single node. This is a typical effect of the class imbalance. Expect to
   need deeper trees and/or class weights.

## 9. Known limitations

- October 2015 used 5-digit airport IDs. 303 of 307 IDs were mapped to IATA
  codes using matching flights from other months (validated: 99.98% of mapped
  October flights match the airport distance). Four IDs (10577, 10581, 10666,
  14098; 405 flights) could not be mapped and remain separate categories.
- The split is random, not chronological. Test flights come from the same
  year as the training flights.
- An airport or airline not seen in training is encoded as all zeros, so it
  only uses the numeric and time features.
