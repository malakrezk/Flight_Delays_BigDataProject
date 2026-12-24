from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DATA, OUT = Path("data"), Path("results")
OUT.mkdir(exist_ok=True)
DELAY_MINUTES = 15
MIN_FLIGHTS = 10_000
BLUE = "#2a6fbb"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
CAUSES = ["AIR_SYSTEM_DELAY", "SECURITY_DELAY", "AIRLINE_DELAY",
          "LATE_AIRCRAFT_DELAY", "WEATHER_DELAY"]

# 1. Load
text_cols = ["AIRLINE", "ORIGIN_AIRPORT", "DESTINATION_AIRPORT",
             "TAIL_NUMBER", "CANCELLATION_REASON"]
df = pd.read_csv(DATA / "flights.csv", dtype={c: "category" for c in text_cols})
airlines = pd.read_csv(DATA / "airlines.csv").set_index("IATA_CODE")["AIRLINE"]
airports = pd.read_csv(DATA / "airports.csv").set_index("IATA_CODE")["AIRPORT"]

# 2. Explore
print(f"Rows: {len(df):,}   Columns: {df.shape[1]}")
print(f"Duplicate rows: {df.duplicated().sum():,}")
print(f"Cancelled: {df.CANCELLED.mean():.2%}   Diverted: {df.DIVERTED.mean():.2%}")

missing = pd.DataFrame({"missing": df.isna().sum(),
                        "percent": (df.isna().mean() * 100).round(2)})
missing = missing.sort_values("missing", ascending=False)
missing.to_csv(OUT / "missing_values.csv")
print("\nMissing values:\n", missing[missing.missing > 0])

stats = df[["DEPARTURE_DELAY", "ARRIVAL_DELAY", "DISTANCE", "AIR_TIME"]].describe().round(2)
stats.to_csv(OUT / "statistics.csv")
print("\nStatistics:\n", stats)

# 3. Delays by airline, airport and month
flown = df[df.ARRIVAL_DELAY.notna()].copy()
flown["DELAYED"] = flown.ARRIVAL_DELAY >= DELAY_MINUTES
print(f"\nCompleted flights: {len(flown):,}   Delayed: {flown.DELAYED.mean():.2%}")

def summarise(data, column):
    t = data.groupby(column, observed=True).agg(
        flights=("DELAYED", "size"),
        delayed_percent=("DELAYED", "mean"),
        mean_delay=("ARRIVAL_DELAY", "mean"),
        median_delay=("ARRIVAL_DELAY", "median"))
    t["delayed_percent"] *= 100
    return t.round(2)

by_airline = summarise(flown, "AIRLINE")
by_airline.index = [airlines.get(c, c) for c in by_airline.index]
by_airline = by_airline.sort_values("delayed_percent")
by_month = summarise(flown, "MONTH")

is_iata = flown.ORIGIN_AIRPORT.isin(airports.index)
print(f"Rows without a 3-letter origin code: {(~is_iata).sum():,} "
      f"in month(s) {sorted(flown.loc[~is_iata, 'MONTH'].unique().tolist())}")
by_airport = summarise(flown[is_iata], "ORIGIN_AIRPORT")
by_airport.insert(0, "airport", [airports[c] for c in by_airport.index])
by_airport = by_airport.sort_values("delayed_percent", ascending=False)
top = by_airport[by_airport.flights >= MIN_FLIGHTS].head(15)

by_airline.to_csv(OUT / "by_airline.csv", index_label="airline")
by_month.to_csv(OUT / "by_month.csv")
by_airport.to_csv(OUT / "by_airport.csv")
print("\nBy airline:\n", by_airline)
print("\nBy month:\n", by_month)
print("\nTop airports:\n", top[["flights", "delayed_percent", "mean_delay"]])

# 4. Charts
plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False})

def save(name):
    plt.tight_layout()
    plt.savefig(OUT / name, dpi=300)
    plt.close()

def bars(labels, values, title, xlabel, name):
    plt.figure(figsize=(8, 5))
    b = plt.barh(labels, values, color=BLUE)
    plt.bar_label(b, fmt="%.1f", padding=3)
    plt.title(title)
    plt.xlabel(xlabel)
    plt.margins(x=0.1)
    save(name)

late = "Flights arriving 15+ min late (%)"
bars(by_airline.index, by_airline.delayed_percent,
     "Delayed flights by airline, 2015", late, "1_airline.png")
bars(top.index[::-1].astype(str), top.delayed_percent[::-1],
     "15 origin airports with the highest delay rate, 2015", late, "2_airport.png")

plt.figure(figsize=(8, 4.5))
b = plt.bar([MONTHS[m - 1] for m in by_month.index],
            by_month.delayed_percent, color=BLUE)
plt.bar_label(b, fmt="%.1f", padding=2)
plt.title("Delayed flights by month, 2015")
plt.ylabel(late)
save("3_month.png")

plt.figure(figsize=(8, 4.5))
plt.hist(flown.ARRIVAL_DELAY.clip(-60, 180), bins=80, color=BLUE)
plt.axvline(DELAY_MINUTES, color="black", linestyle="--", label="15-minute threshold")
plt.legend(frameon=False)
plt.title("Arrival delay (values outside -60 to 180 grouped at the ends)")
plt.xlabel("Arrival delay (minutes)")
plt.ylabel("Flights")
save("4_distribution.png")

cause = flown[CAUSES].sum().sort_values()
bars([c.replace("_DELAY", "").replace("_", " ").title() for c in cause.index],
     cause / cause.sum() * 100, "Share of delay minutes by cause, 2015",
     "Share of delay minutes (%)", "5_causes.png")

print("\nDone. Charts are in the results folder.")