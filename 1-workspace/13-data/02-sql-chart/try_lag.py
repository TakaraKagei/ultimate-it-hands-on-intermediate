"""北山店の「7行前」と比べてみる（読んで、動かして使う）。

日ごとの売上を、LAG(amount, 7) で「7行前」と比べると、どの日と比べることになるかを確かめる。
"""

import csv
import sqlite3

conn = sqlite3.connect(":memory:")
conn.execute("CREATE TABLE sales (date TEXT, store TEXT, item TEXT, qty INTEGER, amount INTEGER)")
with open("data/sales.csv", encoding="utf-8", newline="") as f:
    conn.executemany("INSERT INTO sales VALUES (:date, :store, :item, :qty, :amount)", csv.DictReader(f))

SQL = """
WITH d AS (SELECT date, SUM(amount) AS amount FROM sales WHERE store = '北山' GROUP BY date)
SELECT date, amount, LAG(date, 7) OVER (ORDER BY date), LAG(amount, 7) OVER (ORDER BY date)
FROM d
"""
print("日付        売上    7行前の日付  7行前の売上")
for date, amount, lag_date, lag_amount in conn.execute(SQL):
    if "2027-02-28" <= date <= "2027-03-03":
        print(f"{date}  {amount:>6}  {lag_date}   {lag_amount:>6}")
