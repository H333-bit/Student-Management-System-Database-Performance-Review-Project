import mysql.connector
import csv
import os
import time
import math
import matplotlib.pyplot as plt

# ---------------- CONFIG ----------------
EXPERIMENT_RUNS = 30
REPORT_CSV = "mysql_query_report.csv"
HISTOGRAM_IMG = "mysql_query_histogram.png"

# ---------------- MySQL Connection ----------------
conn = mysql.connector.connect(
    host="localhost", user="root", password="warwar", database="student_db"
)
cursor = conn.cursor(dictionary=True)


# ---------------- CSV Import ----------------
def import_csv_to_mysql(csv_path):
    cursor.execute("TRUNCATE TABLE students")

    with open(csv_path, newline="", encoding="utf-8") as csvfile:
        reader = csv.DictReader(csvfile)
        rows = [(int(row["age"]),) for row in reader]

    cursor.executemany("INSERT INTO students (age) VALUES (%s)", rows)
    conn.commit()

    print(f"Imported {len(rows)} records into MySQL.")


# ---------------- Helpers ----------------
def get_total_rows():
    cursor.execute("SELECT COUNT(*) AS total FROM students")
    return cursor.fetchone()["total"]


def get_limit(percentage):
    return math.ceil(get_total_rows() * percentage)


def confidence_interval_95(successes, n):
    if n == 0:
        return (0, 0)
    p = successes / n
    margin = 1.96 * math.sqrt((p * (1 - p)) / n)
    return (max(0, p - margin), min(1, p + margin))


# ---------------- Queries ----------------
def query_25_percent():
    limit = get_limit(0.25)
    start = time.perf_counter()
    cursor.execute("SELECT age FROM students WHERE age > 20 LIMIT %s", (limit,))
    rows = cursor.fetchall()
    end = time.perf_counter()
    c = len(rows)
    return (end - start) * 1000, c, limit


def query_50_percent():
    limit = get_limit(0.50)
    start = time.perf_counter()
    cursor.execute("SELECT age FROM students ORDER BY age ASC LIMIT %s", (limit,))
    rows = cursor.fetchall()
    end = time.perf_counter()
    c = sum(1 for r in rows if r["age"] > 20)
    return (end - start) * 1000, c, limit


def query_75_percent():
    limit = get_limit(0.75)
    start = time.perf_counter()
    cursor.execute(
        """
        SELECT COUNT(*) AS cnt
        FROM (SELECT age FROM students LIMIT %s) AS sub
        WHERE age > 20
    """,
        (limit,),
    )
    c = cursor.fetchone()["cnt"]
    end = time.perf_counter()
    return (end - start) * 1000, c, limit


def query_100_percent():
    total = get_total_rows()
    start = time.perf_counter()
    cursor.execute("SELECT COUNT(*) AS cnt FROM students WHERE age > 20")
    c = cursor.fetchone()["cnt"]
    end = time.perf_counter()
    return (end - start) * 1000, c, total


# ---------------- Experiment Runner ----------------
def run_experiment(query_func):
    times = []
    for _ in range(EXPERIMENT_RUNS):
        t, _, _ = query_func()
        times.append(t)

    avg = sum(times) / EXPERIMENT_RUNS
    std = math.sqrt(sum((t - avg) ** 2 for t in times) / EXPERIMENT_RUNS)

    t, c, n = query_func()
    p = c / n
    ci = confidence_interval_95(c, n)

    return avg, std, c, n, p, ci


# ---------------- Run All + Export ----------------
def run_all_queries():
    labels = ["25%", "50%", "75%", "100%"]
    functions = [
        query_25_percent,
        query_50_percent,
        query_75_percent,
        query_100_percent,
    ]

    avg_times = []
    report_rows = []

    print(f"\nEach query executed {EXPERIMENT_RUNS} times\n")

    for label, func in zip(labels, functions):
        avg, std, c, n, p, ci = run_experiment(func)

        print(
            f"{label} → count={c}/{n}, "
            f"proportion={p:.4f}, "
            f"95% CI={ci}, "
            f"avg={avg:.2f} ms, std={std:.2f} ms"
        )

        avg_times.append(avg)

        report_rows.append(
            [
                label,
                c,
                n,
                round(p, 6),
                round(ci[0], 6),
                round(ci[1], 6),
                round(avg, 3),
                round(std, 3),
                EXPERIMENT_RUNS,
            ]
        )

    # ---- Export CSV ----
    with open(REPORT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "Data_Percentage",
                "Count_Age_GT_20",
                "Total_Considered",
                "Proportion",
                "CI_Lower_95",
                "CI_Upper_95",
                "Avg_Time_ms",
                "Std_Dev_ms",
                "Runs",
            ]
        )
        writer.writerows(report_rows)

    print(f"\nCSV report saved: {REPORT_CSV}")

    # ---- Save Histogram ----
    plt.figure()
    plt.bar(labels, avg_times)
    plt.xlabel("Percentage of Data Used")
    plt.ylabel("Average Execution Time (ms)")
    plt.title(f"MySQL Query Execution Time (avg of {EXPERIMENT_RUNS} runs)")

    for i, t in enumerate(avg_times):
        plt.text(i, t + 5, f"{t:.1f} ms", ha="center")

    plt.tight_layout()
    plt.savefig(HISTOGRAM_IMG)
    plt.show()

    print(f"Histogram saved: {HISTOGRAM_IMG}")


# ---------------- Main ----------------
if __name__ == "__main__":
    user_input = input("Enter path to CSV file (e.g. ~/students.csv): ").strip()
    csv_path = os.path.expanduser(user_input)

    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    import_csv_to_mysql(csv_path)
    run_all_queries()

    cursor.close()
    conn.close()
