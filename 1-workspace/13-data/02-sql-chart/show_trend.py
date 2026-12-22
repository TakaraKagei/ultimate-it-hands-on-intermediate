"""trend.py を使って、移動平均と前週比を表示し、グラフを chart.png に保存する（読んで、動かして使う）。"""

from trend import load, moving_average, plot_moving_average, week_over_week

conn = load("data/sales.csv")
ma = moving_average(conn)
print("== 7日の移動平均（3月1日〜3日）")
print(ma[ma["date"].between("2027-03-01", "2027-03-03")].to_string(index=False))
print("\n== 前週比（%）")
print(week_over_week(conn).pivot(index="week", columns="store", values="vs_prev").to_string())
plot_moving_average(ma, "chart.png")
print("\nchart.png に保存しました")
