"""売り上げのレポートを表示する入口。

使い方（04-package フォルダで）:
    python main.py
"""

from cafe.orders import read_orders, totals_by_table
from cafe.report import format_report

if __name__ == "__main__":
    print(format_report(totals_by_table(read_orders())))
