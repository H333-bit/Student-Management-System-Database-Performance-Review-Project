import mysql.connector
from pymongo import MongoClient
from neo4j import GraphDatabase
import csv
import os
import time
import math
import matplotlib.pyplot as plt

EXPERIMENT_RUNS = 30
REPORT_CSV = "db_query_report.csv"
HISTOGRAM_IMG = "db_query_histogram.png"

mysql_conn = mysql.connector.connect(
    host="localhost", user="root", password="warwarnever", database="student_db"
)
mysql_cursor = mysql_conn.cursor(dictionary=True)

mongo_client = MongoClient("mongodb://localhost:27017/")
mongo_db = mongo_client["student_db"]
mongo_col = mongo_db["students"]

NEO4J_URI = "bolt://127.0.0.1:7687"
NEO4J_USER = "neo4j"
NEO4J_PASSWORD = "warwarnever"

neo4j_driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))


def neo4j_clear():
    with neo4j_driver.session() as session:
        session.run("MATCH (s:Student) DETACH DELETE s")


def neo4j_add_student(sid, name, age, grade):
    with neo4j_driver.session() as session:
        session.run(
            "CREATE (:Student {id:$id, name:$name, age:$age, grade:$grade})",
            id=sid,
            name=name,
            age=age,
            grade=grade,
        )


def neo4j_remove_student(sid):
    with neo4j_driver.session() as session:
        session.run("MATCH (s:Student {id:$id}) DETACH DELETE s", id=sid)


def neo4j_change_grade(sid, grade):
    with neo4j_driver.session() as session:
        session.run(
            "MATCH (s:Student {id:$id}) SET s.grade=$grade", id=sid, grade=grade
        )


def neo4j_view_students(limit):
    with neo4j_driver.session() as session:
        result = session.run("MATCH (s:Student) RETURN s LIMIT $limit", limit=limit)
        return [dict(r["s"]) for r in result]


def import_csv(csv_path):
    mysql_cursor.execute("TRUNCATE TABLE students")
    mongo_col.delete_many({})
    neo4j_clear()

    mysql_rows = []
    mongo_docs = []

    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row["name"]
            age = int(row["age"])
            grade = row["grade"]
            mysql_rows.append((name, age, grade))
            mongo_docs.append({"name": name, "age": age, "grade": grade})

    mysql_cursor.executemany(
        "INSERT INTO students (name, age, grade) VALUES (%s, %s, %s)", mysql_rows
    )
    mysql_conn.commit()

    mongo_col.insert_many(mongo_docs)

    mysql_cursor.execute("SELECT student_id, name, age, grade FROM students")
    for r in mysql_cursor.fetchall():
        sid, name, age, grade = r 
        neo4j_add_student(sid, name, age, grade)

    print("CSV imported into MySQL, MongoDB, and Neo4j")


def add_student(name, age, grade):
    mysql_cursor.execute(
        "INSERT INTO students (name, age, grade) VALUES (%s, %s, %s)",
        (name, age, grade),
    )
    mysql_conn.commit()
    sid = mysql_cursor.lastrowid

    mongo_col.insert_one({"id": sid, "name": name, "age": age, "grade": grade})
    neo4j_add_student(sid, name, age, grade)
    print("Student added")


def remove_student(sid):
    mysql_cursor.execute("DELETE FROM students WHERE id=%s", (sid,))
    mysql_conn.commit()
    mongo_col.delete_one({"id": sid})
    neo4j_remove_student(sid)
    print("Student removed")


def change_grade(sid, grade):
    mysql_cursor.execute("UPDATE students SET grade=%s WHERE id=%s", (grade, sid))
    mysql_conn.commit()
    mongo_col.update_one({"id": sid}, {"$set": {"grade": grade}})
    neo4j_change_grade(sid, grade)
    print("Grade updated")


def view_students(limit):
    print("\n--- MySQL ---")
    mysql_cursor.execute("SELECT student_id,name,age,grade FROM students LIMIT %s", (limit,))
    for r in mysql_cursor.fetchall():
        print(r)

    print("\n--- MongoDB ---")
    for d in mongo_col.find({}, {"_id": 0}).limit(limit):
        print(d)

    print("\n--- Neo4j ---")
    for n in neo4j_view_students(limit):
        print(n)


def menu():
    while True:
        print(
            """
1. Import CSV
2. Add Student
3. Remove Student
4. Change Grade
5. View Students
0. Exit
"""
        )
        choice = input("Choose: ").strip()

        if choice == "1":
            path = input("CSV path: ").strip()
            if os.path.exists(path):
                import_csv(path)
            else:
                print("File not found")

        elif choice == "2":
            add_student(input("Name: "), int(input("Age: ")), input("Grade: "))

        elif choice == "3":
            remove_student(int(input("Student ID: ")))

        elif choice == "4":
            change_grade(int(input("Student ID: ")), input("New Grade: "))

        elif choice == "5":
            view_students(int(input("Rows: ")))

        elif choice == "0":
            break

        else:
            print("Invalid option")

    mysql_cursor.close()
    mysql_conn.close()
    mongo_client.close()
    neo4j_driver.close()


if __name__ == "__main__":
    menu()
