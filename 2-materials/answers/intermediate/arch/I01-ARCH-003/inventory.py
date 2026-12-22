"""いくつもの店舗から使われる在庫。再送と、同時の書きかえに強くする。

- reserve：注文ごとの冪等性キーで、同じ注文が何度届いても、在庫は1回だけ減らす
- read・write：版番号（version）を使い、読んだ後にだれかが書きかえていたら、書きかえない
- adjust：書きかえに失敗したら、読み直してやり直す
"""


class Inventory:
    def __init__(self, stock):
        self.stock = dict(stock)
        self.versions = {item: 1 for item in self.stock}
        self.results = {}  # 冪等性キー → (注文の中身, 返した結果)

    def reserve(self, key, item, qty):
        """在庫を qty 減らす。同じ key なら、2回目からは前と同じ結果を返すだけ。"""
        request = (item, qty)
        if key in self.results:
            saved_request, saved_result = self.results[key]
            if saved_request != request:
                raise ValueError(f"冪等性キー {key} が、ちがう注文に使われています")
            return dict(saved_result)
        if self.stock[item] < qty:
            result = {"ok": False, "reason": "在庫不足", "left": self.stock[item]}
        else:
            self.stock[item] -= qty
            self.versions[item] += 1
            result = {"ok": True, "left": self.stock[item]}
        self.results[key] = (request, result)
        return dict(result)

    def read(self, item):
        """(在庫, 版番号) を返す。"""
        return self.stock[item], self.versions[item]

    def write(self, item, value, expected_version):
        """版番号が expected_version のままなら書きかえて True。変わっていたら何もせず False。"""
        if self.versions[item] != expected_version:
            return False
        self.stock[item] = value
        self.versions[item] += 1
        return True


def adjust(inventory, item, delta, max_tries=5):
    """在庫を delta だけ増減する。ほかの店舗とぶつかったら、読み直してやり直す。"""
    for _ in range(max_tries):
        value, version = inventory.read(item)
        if inventory.write(item, value + delta, version):
            return value + delta
    raise RuntimeError(f"{item} の在庫を、{max_tries} 回やってもうまく書きかえられませんでした")
