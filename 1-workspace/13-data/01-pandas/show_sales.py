"""clean_sales.py を使って、3店舗の売上をまとめて表示する（読んで、動かして使う）。"""

from clean_sales import combine, daily_sales, item_ranking, load_ekimae, load_kitayama, load_menu, load_sanjo

menu = load_menu("data/menu.csv")
frames = [load_sanjo("data/sanjo.csv"), load_kitayama("data/kitayama.csv", menu), load_ekimae("data/ekimae.csv", menu)]
for df in frames:
    print(f"{df['store'].iloc[0]}：{len(df)}行　売上 {df['amount'].sum():,}円")

sales = combine(frames)
print(f"\n合計：{len(sales)}行　売上 {sales['amount'].sum():,}円\n")
print("== 日ごとの売上（最初の7日）")
print(daily_sales(sales).head(7).to_string())
print("\n== 商品ごと")
print(item_ranking(sales).to_string())
