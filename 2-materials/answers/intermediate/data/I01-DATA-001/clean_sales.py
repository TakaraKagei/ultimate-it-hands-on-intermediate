"""3店舗の売上CSVを、同じ形にそろえてまとめる。

そろえた形の列：store（店）, date（日付）, item（商品名）, qty（個数）, amount（金額）
"""

import pandas as pd

COLUMNS = ["store", "date", "item", "qty", "amount"]


def load_menu(path):
    """メニュー（item_code, name, price）を読む。"""
    return pd.read_csv(path, dtype={"item_code": "string", "name": "string"})


def _finish(df, store):
    df = df.assign(store=store)[COLUMNS]
    return df.astype({"store": "string", "item": "string", "qty": "int64", "amount": "int64"})


def load_sanjo(path):
    """三条店：cp932、日付は 2027/03/01、金額は "1,100" のようにカンマ付き。"""
    raw = pd.read_csv(path, encoding="cp932", dtype=str)
    df = pd.DataFrame({
        "date": pd.to_datetime(raw["日付"], format="%Y/%m/%d"),
        "item": raw["商品"],
        "qty": raw["数量"].astype(int),
        "amount": raw["金額"].str.replace(",", "", regex=False).astype(int),
    })
    return _finish(df, "三条")


def load_kitayama(path, menu):
    """北山店：商品はコードで、単価と個数から金額を出す。同じレシートが2回送られた日がある。"""
    raw = pd.read_csv(path, dtype={"receipt_no": str, "item_code": str})
    raw = raw.drop_duplicates(subset="receipt_no")
    merged = raw.merge(menu, on="item_code", how="left", validate="many_to_one")
    if merged["name"].isna().any():
        unknown = sorted(merged.loc[merged["name"].isna(), "item_code"].unique())
        raise ValueError(f"メニューにない商品コード：{unknown}")
    df = pd.DataFrame({
        "date": pd.to_datetime(merged["date"], format="%Y-%m-%d"),
        "item": merged["name"],
        "qty": merged["qty"],
        "amount": merged["qty"] * merged["unit_price"],
    })
    return _finish(df, "北山")


def load_ekimae(path, menu):
    """駅前店：BOM付き、日付は 2027-3-1、商品名の前後に空白、個数が空欄の行がある（売上÷単価で埋める）。"""
    raw = pd.read_csv(path, encoding="utf-8-sig", dtype={"商品名": str})
    item = raw["商品名"].str.strip()
    price = item.map(dict(zip(menu["name"], menu["price"])))
    if price.isna().any():
        raise ValueError(f"メニューにない商品名：{sorted(item[price.isna()].unique())}")
    qty = raw["個数"].fillna(raw["売上"] // price)
    df = pd.DataFrame({
        "date": pd.to_datetime(raw["販売日"], format="%Y-%m-%d"),
        "item": item,
        "qty": qty,
        "amount": raw["売上"],
    })
    return _finish(df, "駅前")


def combine(frames):
    """そろえた表を1つにまとめ、日付・店の順に並べる。"""
    return pd.concat(frames, ignore_index=True).sort_values(["date", "store"], kind="stable").reset_index(drop=True)


def daily_sales(df):
    """日ごと・店ごとの売上の合計（行：日付、列：店）。"""
    return df.pivot_table(index="date", columns="store", values="amount", aggfunc="sum", fill_value=0)


def item_ranking(df):
    """商品ごとの個数と金額の合計を、金額の多い順に。"""
    return df.groupby("item").agg(qty=("qty", "sum"), amount=("amount", "sum")).sort_values("amount", ascending=False)
