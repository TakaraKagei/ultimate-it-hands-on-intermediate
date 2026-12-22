"""knn.py を使って、3月の来店数を予測し、標準化するかどうかで比べる（読んで、動かして使う）。"""

from knn import distance, fit_scaler, knn_predict, load, mae, split_by_date, transform

rows = load("data/visits.csv")
train, test = split_by_date(rows, "2027-03-01")
tx, ty = [r["x"] for r in train], [r["y"] for r in train]
qx, qy = [r["x"] for r in test], [r["y"] for r in test]
print(f"学習用：{len(train)}日　テスト用：{len(test)}日（2027年3月）")

mean = sum(ty) / len(ty)
print(f"\nいつも平均（{mean:.1f}人）と言う：誤差 {mae(qy, [mean] * len(qy)):.2f}人")

scaler = fit_scaler(tx)  # 学習用のデータだけで、平均と標準偏差を決める
stx, sqx = transform(tx, scaler), transform(qx, scaler)
print("\n  k   標準化なし   標準化あり")
for k in (1, 3, 5, 10, 20):
    raw = mae(qy, [knn_predict(tx, ty, x, k) for x in qx])
    std = mae(qy, [knn_predict(stx, ty, x, k) for x in sqx])
    print(f"{k:>3}   {raw:>8.2f}人   {std:>8.2f}人")

day = next(r for r in test if r["date"] == "2027-03-07")
print(f"\n== {day['date']}（日曜日）実際は {day['y']:.0f}人　特徴 {day['x']}")
for label, xs, q in [("標準化なし", tx, day["x"]), ("標準化あり", stx, transform([day["x"]], scaler)[0])]:
    near = sorted(range(len(xs)), key=lambda i: distance(xs[i], q))[:5]
    print(f"  {label}：近い5日の平均 {sum(ty[i] for i in near) / 5:.1f}人")
    for i in near:
        print(f"    {train[i]['date']}  {train[i]['x']}  {ty[i]:.0f}人")
