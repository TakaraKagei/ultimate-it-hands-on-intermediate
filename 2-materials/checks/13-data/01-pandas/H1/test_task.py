"""I01-DATA-001-H1 のチェック内容。"""

import tempfile
from pathlib import Path

import pandas as pd

from helpers import TARGET, load

DATA = TARGET / "data"
COLUMNS = ["store", "date", "item", "qty", "amount"]
NAMES = {"ブレンド", "カフェラテ", "抹茶ラテ", "チーズケーキ", "サンドイッチ", "コーヒーゼリー"}


def frames():
    m = load("clean_sales")
    menu = m.load_menu(DATA / "menu.csv")
    return m, menu, m.load_sanjo(DATA / "sanjo.csv"), m.load_kitayama(DATA / "kitayama.csv", menu), m.load_ekimae(DATA / "ekimae.csv", menu)


def check_shape(df, rows, total):
    assert list(df.columns) == COLUMNS, f"列は {COLUMNS} の順にそろえよう：{list(df.columns)}"
    assert len(df) == rows, f"{rows}行になるはず：{len(df)}行"
    assert pd.api.types.is_datetime64_any_dtype(df["date"]), "date は日付の型（datetime）にしよう"
    assert pd.api.types.is_integer_dtype(df["qty"]) and pd.api.types.is_integer_dtype(df["amount"]), "qty と amount は整数の型にしよう"
    assert int(df["amount"].sum()) == total, f"金額の合計が {total} にならない：{int(df['amount'].sum())}"
    assert set(df["item"]) <= NAMES, f"メニューにない商品名がある：{set(df['item']) - NAMES}"


def test_1_三条店を読む():
    _, _, sanjo, _, _ = frames()
    check_shape(sanjo, 469, 358320)
    assert set(sanjo["store"]) == {"三条"}
    assert sanjo["date"].min() == pd.Timestamp("2027-03-01") and sanjo["date"].max() == pd.Timestamp("2027-03-14")


def test_2_北山店を読む():
    m, menu, _, kitayama, _ = frames()
    check_shape(kitayama, 358, 267550)
    assert set(kitayama["store"]) == {"北山"}
    assert (kitayama["qty"] < 0).sum() == 2, "返品（個数がマイナス）の2行は、消さずに残そう"
    with tempfile.TemporaryDirectory() as t:
        bad = Path(t) / "bad.csv"
        bad.write_text("receipt_no,date,time,item_code,qty,unit_price\nK0301-0001,2027-03-01,08:00:00,Z99,1,500\n", encoding="utf-8")
        try:
            m.load_kitayama(bad, menu)
        except ValueError:
            pass
        else:
            raise AssertionError("メニューにない商品コードは、黙って捨てずに ValueError にしよう")


def test_3_駅前店を読む():
    _, menu, _, _, ekimae = frames()
    check_shape(ekimae, 415, 307210)
    assert set(ekimae["item"]) == NAMES, "商品名の前後の空白（全角の空白も）を取ろう"
    price = ekimae["item"].map(dict(zip(menu["name"], menu["price"])))
    assert (ekimae["qty"] * price == ekimae["amount"]).all(), "個数の空欄は、売上 ÷ 単価で埋めよう"


def test_4_まとめて集計する():
    m, _, sanjo, kitayama, ekimae = frames()
    combined = m.combine([ekimae, kitayama, sanjo])
    assert len(combined) == 1242 and list(combined.columns) == COLUMNS
    assert combined["date"].is_monotonic_increasing, "日付の順に並べよう"
    first_day = combined[combined["date"] == combined["date"].min()]
    assert list(dict.fromkeys(first_day["store"])) == sorted(set(first_day["store"])), "同じ日の中は、店の順に並べよう"
    assert list(combined.index) == list(range(1242)), "行の番号（index）を振り直そう"
    daily = m.daily_sales(combined)
    assert daily.shape == (14, 3) and sorted(daily.columns) == ["三条", "北山", "駅前"]
    assert int(daily.loc[pd.Timestamp("2027-03-06"), "三条"]) == 35270
    ranking = m.item_ranking(combined)
    assert list(ranking.columns) == ["qty", "amount"]
    assert ranking.index[0] == "カフェラテ" and int(ranking.iloc[0]["amount"]) == 292600 and int(ranking.iloc[0]["qty"]) == 532
    assert list(ranking["amount"]) == sorted(ranking["amount"], reverse=True)
