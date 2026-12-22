"""分散システムで起きる2つの問題を、自分の inventory.py で確かめる。

    python run_sync.py

1. 再送：返事が届かなかった注文を、アプリがもう一度送る。在庫が二重に減らないか
2. 時計のずれ：2つの店舗が同時に在庫を書きかえる。片方の売上が消えないか
"""

from inventory import Inventory, adjust

LOST_REPLIES = {3, 8, 12, 17, 19}  # この注文は、在庫は減ったのに、返事が途中で消える


class NaiveInventory:
    """冪等性キーを使わない、そのまま減らす在庫（比べるため）。"""

    def __init__(self, stock):
        self.stock = dict(stock)

    def reserve(self, key, item, qty):
        self.stock[item] -= qty
        return {"ok": True, "left": self.stock[item]}


def send_orders(inv):
    for n in range(1, 21):
        key = f"order-{n}"
        inv.reserve(key, "sakura_beans", 1)
        if n in LOST_REPLIES:  # 返事が来ないので、アプリは同じ注文をもう一度送る
            inv.reserve(key, "sakura_beans", 1)
    return inv.stock["sakura_beans"]


def resend_demo():
    print("1. 再送（20件の注文。5件は返事が消えて、もう一度送る）")
    print(f"   キーなし　　　：在庫 30 → {send_orders(NaiveInventory({'sakura_beans': 30}))}（正しくは 10）")
    print(f"   冪等性キーあり：在庫 30 → {send_orders(Inventory({'sakura_beans': 30}))}")


def clock_demo():
    print("2. 時計のずれ（在庫10。A店が3つ、B店が2つ、ほぼ同時に売る。B店の時計は5分遅れ）")
    # 時刻で新しいほうを残すやり方：A は 12:00:00、B は本当は 12:00:30 だが、時計では 11:55:30
    records = [("A店", "12:00:00", 10 - 3), ("B店", "11:55:30", 10 - 2)]
    latest = max(records, key=lambda r: r[1])
    print(f"   時刻で新しいほうを残す：在庫 {latest[2]}（{latest[0]}の書き込みが残り、正しくは 5）")

    inv = Inventory({"sakura_beans": 10})
    original_write = inv.write
    state = {"first": True}

    def write_with_a_store_sneaking_in(item, value, expected_version):
        # B 店が読んでから書くまでの間に、A 店の書き込みが割り込む
        if state["first"]:
            state["first"] = False
            a_value, a_version = inv.read(item)
            original_write(item, 10 - 3, a_version)
        return original_write(item, value, expected_version)

    inv.write = write_with_a_store_sneaking_in
    adjust(inv, "sakura_beans", -2)
    print(f"   版番号で確かめる　　　：在庫 {inv.read('sakura_beans')[0]}")


if __name__ == "__main__":
    resend_demo()
    clock_demo()
