"""交差検証で、モデルとハイパーパラメータを選ぶ。"""


def kfold(n, k):
    """0..n-1 を、順番のまま k 個のかたまりに分け、[(学習の番号, 確かめの番号), …] を返す。

    かたまりの大きさは、前から順に n // k + 1 か n // k（余りを前のかたまりに1つずつ足す）。
    """
    sizes = [n // k + (1 if i < n % k else 0) for i in range(k)]
    folds, start = [], 0
    for size in sizes:
        valid = list(range(start, start + size))
        train = list(range(0, start)) + list(range(start + size, n))
        folds.append((train, valid))
        start += size
    return folds


def rolling_origin(n, initial, horizon):
    """時間の順を守る分け方。最初の initial 個で学習し、次の horizon 個で確かめる。これを horizon ずつ進める。

    確かめる番号が n を超える分は作らない。
    """
    folds, end = [], initial
    while end + horizon <= n:
        folds.append((list(range(0, end)), list(range(end, end + horizon))))
        end += horizon
    return folds


def cross_validate(model, x, y, folds, score):
    """分け方ごとに、学習の番号で学習し、確かめの番号で score を計算して、リストで返す。"""
    results = []
    for train, valid in folds:
        pred = model([x[i] for i in train], [y[i] for i in train], [x[i] for i in valid])
        results.append(score([y[i] for i in valid], pred))
    return results


def compare(models, x, y, folds, score):
    """{名前: モデル} を交差検証し、平均の小さい順に [(名前, 平均, 各回のリスト), …] を返す。"""
    table = []
    for name, model in models.items():
        scores = cross_validate(model, x, y, folds, score)
        table.append((name, sum(scores) / len(scores), scores))
    return sorted(table, key=lambda r: r[1])
