"""1か月の費用を見積もり、予算の知らせが出るかを確かめる。

    python run_cost.py

値段は pricing_sample.yaml（練習用の架空の値段）、使う量は usage.yaml から読む。
"""

from pathlib import Path

import yaml

from cost import alerts, estimate, forecast

HERE = Path(__file__).parent
BUDGET = 3000          # 1か月の予算（円）
SPENT_BY_DAY_12 = 1400  # 12日目までに使った額（円）


def main():
    pricing = yaml.safe_load((HERE / "pricing_sample.yaml").read_text(encoding="utf-8"))
    usage = yaml.safe_load((HERE / "usage.yaml").read_text(encoding="utf-8"))
    result = estimate(pricing, usage)
    print("1か月の見積もり（練習用の架空の値段）")
    for name, cost in result["items"].items():
        print(f"  {name:<30} {cost:>9.1f} 円")
    print(f"  {'合計（切り上げ）':<26} {result['total']:>7} 円")
    print(f"予算 {BUDGET} 円に対する知らせ（実際）：{alerts(result['total'], BUDGET)}")
    expected = forecast(SPENT_BY_DAY_12, day=12, days_in_month=30)
    print(f"12日目までに {SPENT_BY_DAY_12} 円 → 月末の見込み {expected} 円、知らせ（見込み）：{alerts(expected, BUDGET)}")


if __name__ == "__main__":
    main()
