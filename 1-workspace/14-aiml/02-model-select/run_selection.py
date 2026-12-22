"""model_select.py を使って、モデルを比べて選び、最後に3月のデータで1回だけ確かめる（読んで、動かして使う）。"""

from model_select import compare, kfold, rolling_origin
from models import knn_model, linear_model, load, mae, mean_model

dates, x, y = load("data/visits.csv")
cut = dates.index("2027-03-01")
train_x, train_y = x[:cut], y[:cut]  # 3月より前：選ぶのに使う
test_x, test_y = x[cut:], y[cut:]    # 3月：最後に1回だけ使う

models = {"いつも平均": mean_model(), **{f"k近傍 k={k}": knn_model(k) for k in (1, 3, 5, 10, 20)}, "直線": linear_model()}

for label, folds in [
    ("時間の順に進める（150日で学習→次の30日で確かめる）", rolling_origin(len(train_x), 150, 30)),
    ("順番のまま5つに分ける", kfold(len(train_x), 5)),
]:
    print(f"== {label}：{len(folds)}回")
    for name, avg, scores in compare(models, train_x, train_y, folds, mae):
        print(f"  {name:<10}  平均 {avg:6.2f}人   各回 {[round(s, 1) for s in scores]}")
    print()

best = compare(models, train_x, train_y, rolling_origin(len(train_x), 150, 30), mae)[0][0]
pred = models[best](train_x, train_y, test_x)
print(f"選んだモデル：{best}　3月の誤差：{mae(test_y, pred):.2f}人")
