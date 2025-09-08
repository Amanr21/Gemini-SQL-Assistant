# sql.py
import sqlite3
import pandas as pd

# Path to your CSV file (must exist in the same folder)
csv_file = "employees_sample.csv"

# Connect to SQLite database (creates if not exists)
db_file = "Naresh_it_employee1.db"
connection = sqlite3.connect(db_file)
cursor = connection.cursor()

# Drop table if exists
cursor.execute("DROP TABLE IF EXISTS Naresh_it_employee1")

# Read CSV using pandas
df = pd.read_csv(csv_file)

# Debug: Show detected columns
print("CSV Columns:", list(df.columns))

# Create convenience column "employee_name"
if "first_name" in df.columns and "last_name" in df.columns and "employee_name" not in df.columns:
    df["employee_name"] = df["first_name"] + " " + df["last_name"]

# Write DataFrame to SQLite
df.to_sql("Naresh_it_employee1", connection, if_exists="replace", index=False)

# Show brief info
print("Inserted rows:", len(df))
print("Columns in DB:", list(df.columns))

# Show first 5 rows
sample = cursor.execute("SELECT * FROM Naresh_it_employee1 LIMIT 5").fetchall()
print("\nSample rows (up to 5):")
for row in sample:
    print(row)

connection.commit()
connection.close()
