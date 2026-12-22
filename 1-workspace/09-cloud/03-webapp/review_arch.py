"""構成のファイル（JSON）を読んで、だれがだれに届くかと、危ないところを表示する。

    python review_arch.py yamada_arch.json
    python review_arch.py arch.json

届くかどうかの判定と、危ないところの見つけ方は、sg_check.py に書く。
"""

import json
import sys
from pathlib import Path

from sg_check import can_reach, find_risks

CHECKS = [
    ("internet", "alb"), ("internet", "app"), ("internet", "db"),
    ("alb", "app"), ("alb", "db"), ("app", "db"),
]


def main(path):
    arch = json.loads(Path(path).read_text(encoding="utf-8"))
    print(f"{path} の届き方")
    for src, dst in CHECKS:
        port = arch["resources"][dst]["port"]
        mark = "届く" if can_reach(arch, src, dst, port) else "届かない"
        print(f"  {src:>8} → {dst:<3} :{port:<5} {mark}")
    risks = find_risks(arch)
    print(f"危ないところ：{len(risks)}件")
    for resource, risk in risks:
        print(f"  - {resource}: {risk}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "yamada_arch.json")
