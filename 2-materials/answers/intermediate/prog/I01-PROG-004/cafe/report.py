"""店長に見せるレポート。"""


def format_report(totals):
    """集計結果を、店長に見せる文章（複数行の文字列）にする。"""
    lines = ["テーブル別の売り上げ"]
    for table in sorted(totals):
        lines.append(f"  テーブル{table}: {totals[table]:,}円")
    lines.append(f"  合計: {sum(totals.values()):,}円")
    return "\n".join(lines)
