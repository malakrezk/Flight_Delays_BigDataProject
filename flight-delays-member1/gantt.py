from datetime import date, timedelta
import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

# 1. Plan
START = date(2026, 12, 23)
TASKS = [
    ("Dataset, Docker and HDFS", "Member 1", 0, 1),
    ("EDA and charts", "Member 1", 0, 2),
    ("Spark setup", "Member 2", 2, 3),
    ("Preprocessing and train/test split", "Member 2", 5, 6),
    ("Logistic Regression", "Member 3", 11, 6),
    ("Decision Tree", "Member 4", 11, 6),
    ("Model comparison", "Member 4", 17, 3),
    ("IEEE paper", "All", 2, 20),
    ("Final review", "All", 22, 2),
]
COLORS = {"Member 1": "#24487a", "Member 2": "#1a6b60", "Member 3": "#80591f",
          "Member 4": "#674a8f", "All": "#666666"}

# 2. Chart
fig, ax = plt.subplots(figsize=(10, 4.8))
seen = set()
for i, (task, owner, first, days) in enumerate(TASKS):
    ax.barh(i, days, left=mdates.date2num(START + timedelta(first)), height=0.6,
            color=COLORS[owner], label=None if owner in seen else owner)
    seen.add(owner)
ax.set_yticks(range(len(TASKS)), [t[0] for t in TASKS])
ax.invert_yaxis()
ax.xaxis_date()
ax.xaxis.set_major_locator(mdates.DayLocator(interval=3))
ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
ax.grid(axis="x", alpha=0.3)
ax.set_axisbelow(True)
ax.set_title("Project timeline")
ax.legend(ncol=5, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.1))

# 3. Save
plt.tight_layout()
plt.savefig("results/gantt.png", dpi=300)
print("Saved results/gantt.png")