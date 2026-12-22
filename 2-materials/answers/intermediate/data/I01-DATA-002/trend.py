"""売上をSQLiteに入れ、SQLで日ごと・7日の移動平均・前週比を出して、グラフにする。"""

import csv
import sqlite3

import matplotlib

matplotlib.use("Agg")  # 画面のない環境でも、ファイルに描けるようにする
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

LABELS = {"三条": "Sanjo", "北山": "Kitayama", "駅前": "Ekimae"}

DAILY_SQL = """
WITH RECURSIVE days(date) AS (
    SELECT MIN(date) FROM sales
    UNION ALL
    SELECT date(date, '+1 day') FROM days WHERE date < (SELECT MAX(date) FROM sales)
),
stores AS (SELECT DISTINCT store FROM sales)
SELECT d.date, s.store, COALESCE(SUM(x.amount), 0) AS amount
FROM days AS d
CROSS JOIN stores AS s
LEFT JOIN sales AS x ON x.date = d.date AND x.store = s.store
GROUP BY d.date, s.store
ORDER BY d.date, s.store
"""


def load(csv_path):
    """CSV を、メモリの中の SQLite の sales 表に入れて、接続を返す。"""
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE sales (date TEXT NOT NULL, store TEXT NOT NULL, item TEXT NOT NULL, qty INTEGER NOT NULL, amount INTEGER NOT NULL)")
    with open(csv_path, encoding="utf-8", newline="") as f:
        rows = [(r["date"], r["store"], r["item"], int(r["qty"]), int(r["amount"])) for r in csv.DictReader(f)]
    conn.executemany("INSERT INTO sales VALUES (?, ?, ?, ?, ?)", rows)
    return conn


def daily(conn):
    """すべての日・すべての店の売上（売れなかった日は 0）。列は date, store, amount。"""
    return pd.read_sql_query(DAILY_SQL, conn)


def moving_average(conn, days=7):
    """日ごとの売上に、直前 days 日（その日を含む）の平均 ma を足す。そろわない最初の日は NULL。"""
    sql = f"""
    WITH daily AS ({DAILY_SQL})
    SELECT date, store, amount,
           CASE WHEN COUNT(*) OVER w = :days THEN ROUND(AVG(amount) OVER w, 1) END AS ma
    FROM daily
    WINDOW w AS (PARTITION BY store ORDER BY date ROWS BETWEEN :days - 1 PRECEDING AND CURRENT ROW)
    ORDER BY date, store
    """
    return pd.read_sql_query(sql.replace(":days - 1", str(days - 1)), conn, params={"days": days})


def week_over_week(conn):
    """週（月曜はじまり）ごと・店ごとの売上と、前の週との比（%、小数1けた）。最初の週は NULL。"""
    sql = f"""
    WITH daily AS ({DAILY_SQL}),
    weekly AS (
        SELECT date(date, '-' || ((CAST(strftime('%w', date) AS INTEGER) + 6) % 7) || ' days') AS week,
               store, SUM(amount) AS amount
        FROM daily GROUP BY week, store
    )
    SELECT week, store, amount,
           ROUND(100.0 * amount / LAG(amount) OVER (PARTITION BY store ORDER BY week), 1) AS vs_prev
    FROM weekly
    ORDER BY week, store
    """
    return pd.read_sql_query(sql, conn)


def plot_moving_average(df, path):
    """moving_average の結果を、店ごとの折れ線グラフにして PNG に保存する。"""
    fig, ax = plt.subplots(figsize=(10, 4.5))
    for store, part in df.groupby("store"):
        dates = pd.to_datetime(part["date"])
        line = ax.plot(dates, part["amount"], alpha=0.25)[0]
        ax.plot(dates, part["ma"], color=line.get_color(), linewidth=2, label=f"{LABELS.get(store, store)} (7-day avg)")
    ax.set_xlabel("date")
    ax.set_ylabel("sales (JPY)")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()
    fig.savefig(path, dpi=100)
    plt.close(fig)
