# Handoff: Member 1 to Member 2

## Set up HDFS
1. Unzip this folder and open it in VS Code.
2. Download the dataset: https://www.kaggle.com/datasets/usdot/flight-delays
3. Put flights.csv, airlines.csv and airports.csv directly inside a folder named data.
4. Open Docker Desktop, then run these one at a time:

       docker compose up -d
       docker compose exec namenode hdfs dfs -mkdir -p /flight-delays/raw
       docker compose exec namenode hdfs dfs -put /dataset/flights.csv /dataset/airlines.csv /dataset/airports.csv /flight-delays/raw/
       docker compose exec namenode hdfs dfs -ls -h /flight-delays/raw

5. Check http://localhost:9871 for 1 live node.

## Connect Spark
- Run Spark in a container on the Docker network: bigdata
- Read from: hdfs://namenode:8020/flight-delays/raw/flights.csv
- Save to: hdfs://namenode:8020/flight-delays/processed/

## Data facts
- 5,819,079 rows, 31 columns, 0 duplicate rows
- 5,714,008 completed flights, 18.61% delayed (imbalanced)

## Rules for preprocessing
- Target: delayed = 1 if ARRIVAL_DELAY >= 15, otherwise 0
- Remove rows where ARRIVAL_DELAY is missing (cancelled or diverted).
- Do not delete rows because the delay cause columns are empty.
- October uses 5-digit airport codes. Convert them or handle them separately.
- Do not use these as model inputs, because they are known only after the flight:
  ARRIVAL_DELAY, ARRIVAL_TIME, ELAPSED_TIME, AIR_TIME, WHEELS_ON, TAXI_IN,
  CANCELLED, DIVERTED, CANCELLATION_REASON and the five delay cause columns.
- Team decision: to predict before departure, also leave out DEPARTURE_TIME,
  DEPARTURE_DELAY, TAXI_OUT and WHEELS_OFF.
- Members 3 and 4 must use the same train/test split.