# Member 2 - Diagrams and IEEE Paper Content

All numbers in this file come from `results/preprocessing_results.md`, which
`preprocessing.py` writes on every run.

## Diagram 1 - System architecture

```mermaid
flowchart LR
    subgraph HOST["Host computer (Docker Desktop)"]
        DATA["data/<br/>flights.csv, airlines.csv, airports.csv"]
        CODE["preprocessing.py"]
        RES["results/<br/>preprocessing_results.md<br/>october_airport_mapping.csv"]
    end

    subgraph NET["Docker network: bigdata"]
        subgraph HDFS["Storage: Hadoop HDFS 3.3.6"]
            NN["namenode<br/>file system metadata<br/>RPC port 8020"]
            DN["datanode<br/>data blocks"]
        end
        SPARK["Processing: spark container<br/>Apache Spark 3.5.3, PySpark, MLlib<br/>local mode, 3 GB driver"]
    end

    DATA -- "hdfs dfs -put (Member 1)" --> NN
    NN --- DN
    CODE -- "mounted at /app" --> SPARK
    SPARK -- "1. read raw CSV<br/>hdfs://namenode:8020" --> NN
    SPARK -- "2. write Parquet train/test<br/>and fitted pipeline" --> NN
    SPARK -- "3. statistics" --> RES
    NN -- "processed train/test" --> ML["Members 3 and 4<br/>Logistic Regression, Decision Tree"]
```

## Diagram 2 - Data lifecycle

```mermaid
flowchart TD
    A["Acquisition<br/>Kaggle 2015 Flight Delays (US DOT)<br/>5,819,079 flights, 31 columns"]
    B["Ingestion<br/>HDFS /flight-delays/raw/"]
    C["Loading<br/>Spark reads CSV with an explicit schema"]
    D["Quality checks<br/>missing values, duplicates, invalid values"]
    E["October airport codes<br/>303 of 307 numeric IDs mapped to IATA"]
    F["Cleaning<br/>remove cancelled, diverted and impossible flights<br/>5,714,006 flights remain"]
    G["Target and features<br/>delayed = ARRIVAL_DELAY >= 15 min<br/>11 pre-departure features"]
    H["Split<br/>80% train / 20% test, seed 42"]
    I["Encoding pipeline fitted on train only<br/>StringIndexer, OneHotEncoder, Imputer, VectorAssembler"]
    J["Storage<br/>HDFS /flight-delays/processed/<br/>train and test (Parquet), pipeline_model"]
    K["Use<br/>model training and evaluation (Members 3 and 4)"]

    A --> B --> C --> D --> E --> F --> G --> H --> I --> J --> K
```

---

## IEEE paper content

### A. System Architecture

The system runs as Docker containers on one host, connected by a user-defined
bridge network named `bigdata` (Fig. 1). The storage layer is Hadoop HDFS 3.3.6
with one NameNode and one DataNode (replication factor 1). The processing layer
is a separate container with Apache Spark 3.5.3, PySpark (Python 3.8) and the
MLlib library. Spark runs in local mode, uses all CPU cores of the host and has
a 3 GB driver memory limit. It accesses HDFS by host name through
`hdfs://namenode:8020`; the Hadoop 3.3.4 client included in Spark 3.5.3 is
compatible with the HDFS 3.3.6 servers.

The raw CSV files and all processed outputs are stored in HDFS. Processed data
are written as Parquet, a compressed columnar format: the 565 MB raw CSV
becomes 76 MB of training data and 24 MB of test data. Because all inputs and
outputs use HDFS paths, the same script can run on a multi-node Spark cluster by
changing only the Spark master setting.

### B. Data Lifecycle

The data pass through six stages (Fig. 2): (1) acquisition of the 2015 US
Department of Transportation flight data from Kaggle; (2) ingestion into HDFS
under `/flight-delays/raw/`; (3) loading and quality checks in Spark;
(4) cleaning, target creation and feature engineering; (5) an 80/20 split
followed by an encoding pipeline fitted on the training set; and (6) storage of
the training set, the test set and the fitted pipeline under
`/flight-delays/processed/` in HDFS. The classification models then read the
stored sets directly, so all models use exactly the same training and test
records.

### C. Data Preprocessing

The raw file contains 5,819,079 flights and 31 columns. It is read with an
explicit schema in Spark's FAILFAST mode, which stops the job if any value does
not match its declared type. The job completed, so every null value is a
genuinely missing value; the null counts match those found in the exploratory
analysis. The data contain no exact duplicate rows.

Missing values follow the flight status. All 105,071 flights without
`ARRIVAL_DELAY` are cancelled (89,884) or diverted (15,187) flights. The five
delay-cause columns are empty for 81.72% of the raw records because they are
only reported for delayed flights. Those records were kept because these
columns are not model inputs. Table I lists the cleaning rules in the order
they were applied.

**Table I. Cleaning rules and removed records**

| Rule | Removed |
|---|---:|
| Exact duplicate rows | 0 |
| Cancelled flights | 89,884 |
| Diverted flights | 15,187 |
| Missing `ARRIVAL_DELAY` (after the two rules above) | 0 |
| Month, day or weekday out of range | 0 |
| Scheduled times not valid HHMM clock times | 0 |
| Scheduled duration or distance not positive | 0 |
| Scheduled speed above 700 mph (physically impossible) | 2 |
| **Total removed** | **105,073 (1.81%)** |
| **Remaining flights** | **5,714,006** |

Outliers were handled conservatively. Only two flights were removed as invalid:
their scheduled duration implies a speed above 700 mph, which is not possible
for a commercial aircraft. Extreme but real values were kept, for example
arrival delays of up to 1,971 minutes, flights of up to 4,983 miles and slow
short regional flights. Extreme delays do not distort the binary target: any
delay of 15 minutes or more is simply class 1. After cleaning, none of the
selected input features has a missing value. To handle missing values in future
data, the pipeline still includes a median imputer for numeric features and an
"unknown" category for categorical features.

In October 2015, the dataset records airports with 5-digit numeric identifiers
(for example 10397) instead of the 3-letter IATA codes used in the other eleven
months. The dataset includes no official mapping, so a mapping was derived from
the data. An October flight is matched to flights in other months with the same
airline, flight number, distance and scheduled departure time, and each numeric
identifier is assigned the IATA code with the most matching flights (for
example, 10397 becomes ATL). This mapped 303 of the 307 identifiers, and no IATA
code was assigned to two identifiers. As an independent check, the great-circle
distance between the mapped airports, computed from the airport coordinates in
`airports.csv`, is within 5% of the reported `DISTANCE` for 99.98% of the
checked October flights (484,875 of 484,955). The remaining 80 flights are
Guam (GUM) and Pago Pago (PPG) routes to Honolulu. The same GUM-HNL mismatch
also appears in the other months, which points to the reference coordinates
rather than the mapping. The four unmapped identifiers affect 405 flights
(0.007% of the data) and are kept as separate string categories.

### D. Feature Engineering

The target `delayed` is 1 if `ARRIVAL_DELAY` is at least 15 minutes and 0
otherwise. The cleaned data contain 1,063,437 delayed flights (18.61%) and
4,650,569 on-time flights (81.39%), so the classes are imbalanced.

Because the goal is to predict a delay before departure, only information
available at scheduling time is used. Eleven features are selected (Table II).
Ten are taken directly from the dataset. One is new: `DEP_HOUR`, the scheduled
departure hour (`SCHEDULED_DEPARTURE` div 100). `MONTH`, `DAY_OF_WEEK` and
`DEP_HOUR` are treated as categorical variables because their effect on delays
is not linear; for example, the exploratory analysis showed a 23.48% delay rate
in June but 12.44% in October.

**Table II. Selected features**

| Feature | Type | Categories in training set |
|---|---|---:|
| AIRLINE | categorical | 14 |
| ORIGIN_AIRPORT | categorical | 325 |
| DESTINATION_AIRPORT | categorical | 325 |
| MONTH | categorical | 12 |
| DAY_OF_WEEK | categorical | 7 |
| DEP_HOUR (new) | categorical | 24 |
| DAY | numeric | - |
| SCHEDULED_DEPARTURE | numeric (HHMM) | - |
| SCHEDULED_ARRIVAL | numeric (HHMM) | - |
| SCHEDULED_TIME | numeric (minutes) | - |
| DISTANCE | numeric (miles) | - |

To prevent data leakage, every column that is only known after departure or
arrival is excluded: actual departure and arrival times, departure and arrival
delays, taxi times, wheels-off and wheels-on times, elapsed and air time, the
cancellation and diversion flags, the cancellation reason and the five
delay-cause columns. `YEAR` (always 2015) and the identifiers `FLIGHT_NUMBER`
and `TAIL_NUMBER` are also excluded.

### E. Encoding and Dataset Splitting

The cleaned data are split into 80% training and 20% test data with Spark's
`randomSplit` and a fixed seed of 42. Spark draws the random numbers partition
by partition, so the number of input partitions is fixed at 12. This gives the
same split on any computer, regardless of its number of CPU cores: runs with 4
and 12 cores produced identical training and test sets. The split
contains 4,571,740 training flights (18.62% delayed) and 1,142,266 test flights
(18.58% delayed), so both sets keep the class ratio of the full data.

The data are split before any statistic is computed for encoding. The encoding
pipeline is then fitted on the training set only and applied unchanged to both
sets, so no information from the test set reaches the training data. The
pipeline has four Spark MLlib stages:

1. `StringIndexer` converts each categorical feature to an index. With
   `handleInvalid="keep"`, a category not seen in training, or a missing one,
   receives an extra "unknown" index.
2. `OneHotEncoder` converts each index to a binary vector. The last (unknown)
   index is dropped, so an unseen category becomes an all-zero vector.
3. `Imputer` replaces missing numeric values with the training-set median.
4. `VectorAssembler` joins all features into one sparse `features` vector of
   length 712 (707 one-hot positions plus 5 numeric values).

The numeric features are not scaled. Spark's logistic regression standardizes
features internally by default, and decision trees do not depend on feature
scale. The one-hot features are binary, so the vector works directly with both
`LogisticRegression` and `DecisionTreeClassifier`. The fitted pipeline was
saved to HDFS, reloaded and tested on a flight with an unseen airline, an
unseen airport and a missing scheduled time; it produced a valid 712-length
vector without errors. Both sets were read back from HDFS: they contain the
`features` and `delayed` columns, have no null values in either column, and
together contain all 5,714,006 cleaned flights.

**Table III. Preprocessing summary**

| Item | Value |
|---|---:|
| Original records | 5,819,079 |
| Cleaned records | 5,714,006 |
| Removed records | 105,073 (1.81%) |
| Delayed (class 1) | 1,063,437 (18.61%) |
| On time (class 0) | 4,650,569 (81.39%) |
| Training records | 4,571,740 (80.01%) |
| Test records | 1,142,266 (19.99%) |
| Input features | 11 (6 categorical, 5 numeric) |
| Feature vector length | 712 |

### Limitations

- The October airport mapping is derived from the data, not from an official
  source. It was validated by vote agreement, uniqueness and geographic
  distance, and four identifiers (405 flights) remain unmapped.
- The split is random rather than chronological. It therefore measures how well
  a model generalizes to unseen flights from the same year, not to future
  periods.
- The cluster runs on a single machine (one DataNode, Spark in local mode). It
  demonstrates the architecture, but not the performance of a multi-node
  cluster.
