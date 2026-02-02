
"""
Unified Database Benchmark: MySQL vs MongoDB vs Neo4j
-----------------------------------------------------
- Imports CSV with column: age
- Runs 25%, 50%, 75%, 100% workload queries
- Compares average execution time
- Produces comparison histogram

Requirements:
pip install mysql-connector-python pymongo py2neo matplotlib
"""

import csv
import os
import time
import math
import mysql.connector
from pymongo import MongoClient
from py2neo import Graph
import matplotlib.pyplot as plt

EXPERIMENT_RUNS = 30

# =====================
# MySQL
# =====================
mysql_conn = mysql.connector.connect(
    host="localhost", user="root", password="warwarnever", database="student_db"
)
mysql_cursor = mysql_conn.cursor(dictionary=True)

def mysql_import(csv_path):
    mysql_cursor.execute("TRUNCATE TABLE students")
    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = [(int(r["age"]),) for r in csv.DictReader(f)]
    mysql_cursor.executemany("INSERT INTO students (age) VALUES (%s)", rows)
    mysql_conn.commit()

def mysql_total():
    mysql_cursor.execute("SELECT COUNT(*) c FROM students")
    return mysql_cursor.fetchone()["c"]

def mysql_query(limit_pct):
    limit = math.ceil(mysql_total() * limit_pct)
    start = time.perf_counter()
    mysql_cursor.execute("SELECT age FROM students WHERE age > 20 LIMIT %s", (limit,))
    rows = mysql_cursor.fetchall()
    end = time.perf_counter()
    return (end-start)*1000

# =====================
# MongoDB
# =====================
mongo = MongoClient("mongodb://localhost:27017/")
mongo_col = mongo["student_db"]["students"]

def mongo_import(csv_path):
    mongo_col.delete_many({})
    with open(csv_path, newline="", encoding="utf-8") as f:
        mongo_col.insert_many([{"age": int(r["age"])} for r in csv.DictReader(f)])

def mongo_total():
    return mongo_col.count_documents({})

def mongo_query(limit_pct):
    limit = math.ceil(mongo_total() * limit_pct)
    start = time.perf_counter()
    list(mongo_col.find({"age": {"$gt": 20}}).limit(limit))
    end = time.perf_counter()
    return (end-start)*1000

# =====================
# Neo4j
# =====================
graph = Graph("bolt://localhost:7687", auth=("neo4j", "warwarnever"))

def neo_import(csv_path):
    graph.run("MATCH (n:Student) DETACH DELETE n")
    with open(csv_path, newline="", encoding="utf-8") as f:
        tx = graph.begin()
        for r in csv.DictReader(f):
            tx.run("CREATE (:Student {age:$age})", age=int(r["age"]))
        tx.commit()

def neo_total():
    return graph.run("MATCH (s:Student) RETURN count(s)").evaluate()

def neo_query(limit_pct):
    limit = math.ceil(neo_total() * limit_pct)
    start = time.perf_counter()
    graph.run(
        "MATCH (s:Student) WHERE s.age > 20 RETURN s.age LIMIT $l",
        l=limit
    ).data()
    end = time.perf_counter()
    return (end-start)*1000

# =====================
# Runner
# =====================
def avg_time(fn, pct):
    return sum(fn(pct) for _ in range(EXPERIMENT_RUNS)) / EXPERIMENT_RUNS

def main():
    csv_path = os.path.expanduser(input("Enter CSV path: ").strip())
    if not os.path.exists(csv_path):
        raise FileNotFoundError(csv_path)

    mysql_import(csv_path)
    mongo_import(csv_path)
    neo_import(csv_path)

    pcts = [0.25, 0.50, 0.75, 1.0]
    labels = ["25%", "50%", "75%", "100%"]

    mysql_times = [avg_time(mysql_query, p) for p in pcts]
    mongo_times = [avg_time(mongo_query, p) for p in pcts]
    neo_times = [avg_time(neo_query, p) for p in pcts]

    x = range(len(labels))
    w = 0.25

    plt.figure(figsize=(10,6))
    plt.bar([i-w for i in x], mysql_times, w, label="MySQL")
    plt.bar(x, mongo_times, w, label="MongoDB")
    plt.bar([i+w for i in x], neo_times, w, label="Neo4j")

    plt.xticks(x, labels)
    plt.ylabel("Avg Execution Time (ms)")
    plt.xlabel("Data Percentage")
    plt.title("Database Query Performance Comparison")
    plt.legend()
    plt.tight_layout()
    plt.show()

if __name__ == "__main__":
    main()
