"""Linuxのファイルの権限（所有者・グループ・その他 × 読む・書く・実行）を確かめる道具。"""

ACTIONS = {"read": "file", "write": "file", "list": "dir", "create": "dir"}
R, W, X = 4, 2, 1


def parse_mode(text: str) -> int:
    """"750" や "rwxr-x---" を、数（0o750）にする。"""
    if len(text) == 3 and all(c in "01234567" for c in text):
        return int(text, 8)
    if len(text) == 9:
        mode = 0
        for i, c in enumerate(text):
            want = "rwx"[i % 3]
            if c == want:
                mode |= 1 << (8 - i)
            elif c != "-":
                raise ValueError(f"権限の書き方が正しくありません：{text}")
        return mode
    raise ValueError(f"権限の書き方が正しくありません：{text}")


def to_symbolic(mode: int) -> str:
    """0o750 を "rwxr-x---" にする。"""
    return "".join("rwx"[i % 3] if mode >> (8 - i) & 1 else "-" for i in range(9))


def bits_for(user: str, entry: dict, users: dict) -> int:
    """その人に当てはまる3ビット（0〜7）を返す。所有者なら所有者の分だけを見る。"""
    if user == "root":
        return R | W | X
    mode = parse_mode(entry["mode"])
    if user == entry["owner"]:
        return mode >> 6 & 7
    if entry["group"] in users[user]:
        return mode >> 3 & 7
    return mode & 7


def _parents(path: str) -> list[str]:
    parts = path.strip("/").split("/")
    return ["/" + "/".join(parts[:i]) for i in range(1, len(parts))]


def allowed(user: str, action: str, path: str, tree: list[dict], users: dict) -> bool:
    """user が path に action（read・write・list・create）をできるか。"""
    if action not in ACTIONS:
        raise ValueError(f"知らない操作です：{action}")
    entries = {e["path"]: e for e in tree}
    if path not in entries:
        raise ValueError(f"知らないパスです：{path}")
    entry = entries[path]
    if entry["type"] != ACTIONS[action]:
        raise ValueError(f"{action} は {ACTIONS[action]} に使う操作です：{path}")
    for parent in _parents(path):
        if parent in entries and not bits_for(user, entries[parent], users) & X:
            return False
    bits = bits_for(user, entry, users)
    need = {"read": R, "write": W, "list": R | X, "create": W | X}[action]
    return bits & need == need


def to_commands(tree: list[dict]) -> list[str]:
    """サーバーで同じ権限にするための chown・chmod のコマンドを返す。"""
    cmds = []
    for e in tree:
        cmds.append(f"sudo chown {e['owner']}:{e['group']} {e['path']}")
        cmds.append(f"sudo chmod {e['mode']} {e['path']}")
    return cmds
