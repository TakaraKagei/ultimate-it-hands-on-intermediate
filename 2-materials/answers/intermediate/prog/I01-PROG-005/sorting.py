"""予約の一覧を並べかえる、2つのソート。"""


def identity(x):
    """受け取った値をそのまま返す（key を指定しないときに使う）。"""
    return x


def insertion_sort(items, key=identity):
    """挿入ソートで並べかえた、新しいリストを返す（items は変更しない）。

    key(要素) の小さい順に並べる。key が同じ要素は、元の順番のまま（安定）。
    """
    # ヒント：前から1つずつ取り出し、並べ終わった部分の「正しい位置」まで後ろから比べて差し込む
    result = list(items)
    for i in range(1, len(result)):
        current = result[i]
        j = i - 1
        while j >= 0 and key(result[j]) > key(current):
            result[j + 1] = result[j]
            j -= 1
        result[j + 1] = current
    return result


def merge(left, right, key=identity):
    """並べ終わった2つのリストを、1つの並んだリストにまとめて返す。

    key が同じなら left の要素を先にする（安定にするため）。
    """
    # ヒント：両方の先頭を比べて、小さい方を結果に移す。片方がなくなったら、残りを全部つなげる
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        if key(right[j]) < key(left[i]):
            result.append(right[j])
            j += 1
        else:
            result.append(left[i])
            i += 1
    result.extend(left[i:])
    result.extend(right[j:])
    return result


def merge_sort(items, key=identity):
    """マージソートで並べかえた、新しいリストを返す（items は変更しない）。"""
    # ヒント：要素が1つ以下なら、そのまま返す。それ以外は半分に分けて、それぞれを merge_sort してから merge する
    if len(items) <= 1:
        return list(items)
    middle = len(items) // 2
    return merge(merge_sort(items[:middle], key), merge_sort(items[middle:], key), key)
