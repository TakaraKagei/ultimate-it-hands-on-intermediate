"""コーヒーマシンのログを、人が読める形にする（読んで、動かして使う）。

使い方:
    python decode_log.py machine.log
"""

import sys
from pathlib import Path

from numbers_tool import flags, parse_hex, to_signed

STATUS_NAMES = ["電源オン", "ヒーター", "水が少ない", "豆が少ない", "エラー"]

for line in Path(sys.argv[1]).read_text(encoding="utf-8").splitlines():
    if not line or line.startswith("#"):
        continue
    time, machine, status, temp = line.split()
    fields = dict(part.split("=") for part in (machine, status, temp))
    s = parse_hex(fields["status"])
    celsius = to_signed(parse_hex(fields["temp"]), 16) / 10
    print(f"{time[11:16]} マシン{fields['machine']}  {celsius:6.1f}℃  {'・'.join(flags(s, STATUS_NAMES)) or '（なし）'}")
