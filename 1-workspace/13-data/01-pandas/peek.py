"""3店舗のCSVを、そのまま pandas で読んでみる（読んで、動かして使う）。

何も考えずに読むと、どこで困るかを確かめる。
"""

import pandas as pd

for name in ["sanjo", "kitayama", "ekimae"]:
    path = f"data/{name}.csv"
    print(f"== {path}")
    try:
        df = pd.read_csv(path)
    except UnicodeDecodeError as e:
        print(f"  読めない：UnicodeDecodeError: {e.reason}（位置 {e.start}）")
        continue
    print(f"  {len(df)}行　列：{list(df.columns)}")
    print("  型：" + ", ".join(f"{c}={t}" for c, t in df.dtypes.items()))
    print("  欠けている値：" + ", ".join(f"{c}={n}" for c, n in df.isna().sum().items() if n))
    print(df.head(3).to_string(index=False))
