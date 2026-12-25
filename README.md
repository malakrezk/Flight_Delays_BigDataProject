# Flight Delays: Big Data Project

A big data pipeline that prepares 2015 US flight records for predicting, before departure, whether a flight will arrive at least 15 minutes late. Data is stored in HDFS and processed with PySpark, all in Docker containers.

This is a team project. The repository currently covers data acquisition, exploratory analysis and preprocessing. Model training is not included yet.

## Results so far

| Stage | Records |
|:--|--:|
| Raw flights | 5,819,079 |
| After cleaning | 5,714,006 |
| Training set (80%) | 4,571,740 |
| Test set (20%) | 1,142,266 |

- About 18.6% of completed flights are delayed, so the classes are imbalanced.
- October records use numeric airport IDs. 303 of 307 were mapped back to standard IATA codes.
- Information known only after departure is excluded from the model inputs to avoid data leakage.
- The split is reproducible, with a fixed seed and partition count.

![Flight delays by airline](flight-delays-member1/results/1_airline.png)

## Tech stack

Apache Spark 3.5.3 (PySpark, MLlib), Hadoop HDFS 3.3.6, Docker Compose, Python, pandas

## Getting started

You need Docker Desktop with at least 6 GB of memory. On Windows, use PowerShell.

1. Download the [2015 Flight Delays dataset](https://www.kaggle.com/datasets/usdot/flight-delays) and put `flights.csv` in `flight-delays-member1/data/`. It is too large for GitHub.
2. Start the containers and load the data:

```bash
cd flight-delays-member1
docker compose up -d --build
docker compose exec namenode hdfs dfs -mkdir -p /flight-delays/raw
docker compose exec namenode hdfs dfs -put -f /dataset/flights.csv /dataset/airlines.csv /dataset/airports.csv /flight-delays/raw/
```

3. Run the preprocessing, which takes about 5 to 6 minutes:

```bash
docker compose exec spark spark-submit preprocessing.py
```

## Documentation

- [Preprocessing results](flight-delays-member1/results/preprocessing_results.md)
- [Data setup handoff](flight-delays-member1/HANDOFF.md)
- [Modelling handoff: schema, split and evaluation rules](flight-delays-member1/MEMBER_2_HANDOFF.md)
