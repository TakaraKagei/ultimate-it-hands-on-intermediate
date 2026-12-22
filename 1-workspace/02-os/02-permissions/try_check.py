"""権限の設計が、決めたこと（requirements.json）を守れているかを表にする（読んで、動かして使う）。

使い方:
    python try_check.py shared.json
    python try_check.py shared_fixed.json
"""

import json
import sys
from pathlib import Path

from perm import allowed, to_commands

users = json.loads(Path("users.json").read_text(encoding="utf-8"))
tree = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
reqs = json.loads(Path("requirements.json").read_text(encoding="utf-8"))

ok = 0
for r in reqs:
    got = allowed(r["who"], r["action"], r["path"], tree, users)
    mark = "✅" if got == r["expect"] else "❌"
    ok += got == r["expect"]
    print(f"{mark} {r['who']:9} {r['action']:6} {r['path'].removeprefix('/srv/komorebi'):22} {'できる' if got else 'できない':4}  {r['why']}")
print(f"\n{ok}/{len(reqs)} 件が、決めたとおり")
if ok == len(reqs):
    print("\n# サーバーで動かすコマンド（レビューしてから）")
    print("\n".join(to_commands(tree)))
