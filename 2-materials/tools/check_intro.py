"""新しいPythonの書き方を、説明する前に使っていないかを確かめる。

初級で学んだものは、説明ずみとして数えます（beginner_known.json）。
学習者が書く・読むコード（レッスンの ```python のブロックと、演習の模範解答の .py）に出てくる
構文・関数・メソッド・import を、レッスンの順に調べます。

- 構文・演算子・組み込み関数・文字列やリストなどのメソッドは、そのレッスンか、それより前のレッスンの
  「小さく試そう」の例（```pycon のブロック。>>> で始まる行）に、一度は出てきていなければなりません。
- ライブラリの関数・メソッドと import は、「小さく試そう」の例か、本文の説明（表や文の中の `名前`）の
  どちらかに、使う前に出てきていなければなりません（サーバーやクラウドの中でしか動かせないものがあるため）。

    python 2-materials/tools/check_intro.py            # 検査する（問題があれば終了コード 1）
    python 2-materials/tools/check_intro.py --list     # レッスンごとに、初めて試す書き方を一覧にする

「小さく試そう」の例は、使う前に、その書き方だけを短く動かして結果を見るためのものです。
例を置くときは、何をする書き方なのかを、例のすぐ前の文で説明します。
"""

import argparse
import ast
import builtins
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
LESSONS = ROOT / "2-materials" / "lessons" / "intermediate"
# 初級（別のリポジトリ）で、すでに試した書き方と説明した名前。初級の check_intro.py --dump-known で作る
KNOWN = Path(__file__).resolve().parent / "beginner_known.json"
CHECKS = ROOT / "2-materials" / "checks"
BUILTIN_NAMES = set(dir(builtins))
# 対話モードで、必ず小さく試してから使うメソッド（組み込みの型のもの）
CORE_METHODS = {m for t in (str, bytes, list, dict, set, tuple, int, float) for m in dir(t) if not m.startswith("_")}

SYNTAX = {
    "While": "while（条件が成り立つあいだくり返す）", "For": "for（くり返し）", "If": "if（条件分岐）",
    "With": "with（使い終わったら自動で片付ける）", "Try": "try / except（エラーを受け止める）",
    "ClassDef": "class（クラスを作る）", "FunctionDef": "def（関数を作る）", "Return": "return（関数から値を返す）",
    "Lambda": "lambda（名前のない小さな関数）", "Global": "global", "Assert": "assert（成り立つはずのことを確かめる）",
    "Raise": "raise（エラーを起こす）", "ListComp": "リスト内包表記 [x for x in ...]",
    "DictComp": "辞書内包表記 {k: v for ...}", "SetComp": "集合の内包表記 {x for x in ...}",
    "GeneratorExp": "ジェネレーター式 (x for x in ...)", "IfExp": "条件式（A if 条件 else B）",
    "Yield": "yield", "NamedExpr": "代入式（:=）", "Break": "break（くり返しを抜ける）",
    "Continue": "continue（次のくり返しへ進む）", "AugAssign": "+= などの計算して入れ直す書き方",
    "Delete": "del（消す）", "Starred": "*（まとめて広げる）", "Slice": "スライス [a:b]",
    "Set": "集合 {a, b}", "Tuple": "タプル (a, b)", "Dict": "辞書 {キー: 値}", "List": "リスト [a, b]",
    "JoinedStr": "f文字列 f\"...{値}...\"", "Match": "match（パターンで分ける）", "Subscript": "添え字 [番号] [キー]",
}
OPS = {"Add": "+", "Sub": "-", "Mult": "*", "Div": "/", "FloorDiv": "//", "Mod": "%", "Pow": "**",
       "LShift": "<<", "RShift": ">>", "BitAnd": "&（ビットのAND）", "BitOr": "|（ビットのOR）", "BitXor": "^",
       "Eq": "==", "NotEq": "!=", "Lt": "<", "LtE": "<=", "Gt": ">", "GtE": ">=", "In": "in", "NotIn": "not in",
       "Is": "is", "IsNot": "is not", "And": "and", "Or": "or", "Not": "not"}


def features(src: str) -> set[str]:
    """Python のソースから、使っている書き方の名前を集める。"""
    tree = ast.parse(src)
    out: set[str] = set()
    for n in ast.walk(tree):
        t = type(n).__name__
        if t in SYNTAX:
            out.add(SYNTAX[t])
        if t == "FormattedValue" and n.format_spec is not None:
            out.add("f文字列の書式指定 {値:書式}")
        if t == "Compare":
            if len(n.ops) > 1:
                out.add("比較をつなげる（a < b < c）")
            out.update("演算子 " + OPS[type(o).__name__] for o in n.ops)
        if t == "BinOp":
            out.add("演算子 " + OPS[type(n.op).__name__])
        if t == "BoolOp":
            out.add("演算子 " + OPS[type(n.op).__name__])
        if t == "UnaryOp" and isinstance(n.op, ast.Not):
            out.add("演算子 not")
        if t in ("FunctionDef", "ClassDef") and n.decorator_list:
            out.add("デコレーター（@）")
        if t == "FunctionDef":
            if n.args.defaults or any(d is not None for d in n.args.kw_defaults):
                out.add("引数の初期値（def f(x=1)）")
            if n.args.vararg or n.args.kwarg:
                out.add("*args / **kwargs")
            if n.returns or any(a.annotation for a in n.args.args + n.args.kwonlyargs):
                out.add("型ヒント（x: int、-> str）")
            if ast.get_docstring(n):
                out.add("docstring（関数の説明の文字列）")
        if t == "ClassDef" and n.bases:
            out.add("クラスの継承（class A(B)）")
        if t == "Import":
            out.update("import " + a.name for a in n.names)
        if t == "ImportFrom":
            out.add(f"from {n.module} import")
        if t == "Assign" and any(isinstance(x, ast.Tuple) for x in n.targets):
            out.add("複数の変数に分けて入れる（a, b = ...）")
        if t == "For" and isinstance(n.target, ast.Tuple):
            out.add("複数の変数に分けて入れる（a, b = ...）")
        if t == "Call":
            f = n.func
            if isinstance(f, ast.Name) and f.id in BUILTIN_NAMES:
                out.add(f.id + "()")
            if isinstance(f, ast.Attribute):
                out.add("." + f.attr + "()")
            if n.keywords:
                out.add("キーワード引数（f(x=1)）")
        if t == "If" and isinstance(n.test, ast.Compare) and isinstance(n.test.left, ast.Name) \
                and n.test.left.id == "__name__":
            out.add('if __name__ == "__main__":')
        if t == "Constant" and isinstance(n.value, bytes):
            out.add("バイト列 b\"...\"")
    # 同じコードの中で自分で作った関数・メソッド（def count(self) など）は、説明のいらない名前
    own = {"." + n.name + "()" for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)}
    return out - own


def must_try(name: str) -> bool:
    """対話モードで試す必要があるもの（True）か、本文の説明でもよいもの（False）か。"""
    if name.startswith("import ") or name.startswith("from "):
        return False
    if name.startswith(".") and name.endswith("()"):
        return name[1:-2] in CORE_METHODS
    return True


def explained_names(prose: str) -> set[str]:
    """本文（コードのブロックの外）の `...` に出てくる名前。"""
    names: set[str] = set()
    for code in re.findall(r"`([^`\n]+)`", prose):
        names.update(re.findall(r"[A-Za-z_][A-Za-z0-9_.]*", code))
    return names


def is_explained(name: str, names: set[str]) -> bool:
    if name.startswith(".") and name.endswith("()"):
        bare = name[1:-2]
        return bare in names or any(n.endswith("." + bare) for n in names)
    if name.startswith("import "):
        return name[7:] in names
    if name.startswith("from "):
        return name.split()[1] in names
    return False


def pycon_source(block: str) -> str:
    """>>> と ... で始まる行だけを取り出して、Python のソースにする。"""
    lines = []
    for line in block.splitlines():
        if line.startswith(">>> ") or line == ">>>":
            lines.append(line[4:])
        elif line.startswith("... ") or line == "...":
            lines.append(line[4:])
    return "\n".join(lines)


def lesson_files() -> list[Path]:
    return sorted(LESSONS.glob("[0-9][0-9]-*/[0-9][0-9]-*.md"))


def solutions() -> dict[str, list[Path]]:
    """レッスンID → 演習の模範解答（.py）"""
    found: dict[str, list[Path]] = {}
    for yml in CHECKS.rglob("exercise.yml"):
        meta = yaml.safe_load(yml.read_text(encoding="utf-8"))
        for name in meta.get("files") or []:
            if name.endswith(".py"):
                found.setdefault(meta["lesson"], []).append(ROOT / meta["solution"] / name)
    return found


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", action="store_true", help="レッスンごとに、初めて試す書き方を一覧にする")
    args = ap.parse_args()
    sols = solutions()
    import json
    known = json.loads(KNOWN.read_text(encoding="utf-8"))
    tried: dict[str, str] = {name: "初級" for name in known["tried"]}   # 書き方 → 初めて小さく試したレッスン
    names: set[str] = set(known["names"])                               # これまでの本文の説明に出てきた名前
    problems: list[str] = []
    for page in lesson_files():
        text = page.read_text(encoding="utf-8")
        lid = re.search(r"^id: (\S+)", text, re.M).group(1)
        rel = page.relative_to(LESSONS)
        new_here: set[str] = set()
        for block in re.findall(r"^```pycon[^\n]*\n(.*?)^```", text, re.S | re.M):
            try:
                found = features(pycon_source(block))
            except SyntaxError as e:
                problems.append(f"{rel}：「小さく試そう」の例が Python として読めません（{e.msg}、{e.lineno}行目）")
                continue
            for name in found - tried.keys():
                tried[name] = lid
                new_here.add(name)
        names |= explained_names(re.sub(r"^```.*?^```", "", text, flags=re.S | re.M))
        used: dict[str, str] = {}
        for i, block in enumerate(re.findall(r"^```python[^\n]*\n(.*?)^```", text, re.S | re.M), 1):
            try:
                for name in features(block):
                    used.setdefault(name, f"本文の {i} 番目の python のブロック")
            except SyntaxError:
                pass   # 一部だけを抜き出した例は読めないことがある。模範解答の .py で確かめる
        for sol in sols.get(lid, []):
            if sol.exists():
                for name in features(sol.read_text(encoding="utf-8")):
                    used.setdefault(name, f"模範解答 {sol.relative_to(ROOT)}")
        for name, where in sorted(used.items()):
            if name in tried or (not must_try(name) and is_explained(name, names)):
                continue
            if must_try(name):
                problems.append(f"{rel}（{lid}）：{name} を、小さく試す前に使っています（{where}）")
            else:
                problems.append(f"{rel}（{lid}）：{name} を、説明する前に使っています（{where}）")
        if args.list and new_here:
            print(f"{rel}（{lid}）\n    " + "、".join(sorted(new_here)))
    if args.list:
        return 0
    if problems:
        print("説明する前に使っている書き方があります。使う前のところに「小さく試そう」の例（```pycon）を置き、何をする書き方かを説明しよう。\n")
        print("\n".join("- " + p for p in problems))
        print(f"\n合計 {len(problems)} 件")
        return 1
    print("✅ 新しい書き方は、どれも使う前に小さく試しています")
    return 0


if __name__ == "__main__":
    sys.exit(main())
