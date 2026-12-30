"""journalctl -o short-iso の出力を読んで、サービスの様子をまとめる。"""

import re

LINE = re.compile(r"^(?P<time>\S+) (?P<host>\S+) (?P<source>[^\[\s:]+)(?:\[(?P<pid>\d+)\])?: (?P<message>.*)$")
EXITED = re.compile(r"Main process exited, code=\w+, status=(?P<status>\S+)$")
COUNTER = re.compile(r"restart counter is at (?P<n>\d+)\.$")


def parse_line(line: str) -> dict | None:
    """1行を {time, host, source, pid, message} にする。形が違う行は None。"""
    m = LINE.match(line)
    if not m:
        return None
    d = m.groupdict()
    d["pid"] = int(d["pid"]) if d["pid"] else None
    return d


def summarize(lines: list[str]) -> dict:
    """起動・異常終了・自動の起動し直し・アプリのエラーを数える。"""
    starts = failures = max_counter = 0
    exit_codes: dict[str, int] = {}
    app_errors: dict[str, int] = {}
    gave_up = False
    last_state = "unknown"
    for line in lines:
        d = parse_line(line)
        if d is None:
            continue
        msg = d["message"]
        if d["source"] == "systemd":
            exited = EXITED.search(msg)
            counter = COUNTER.search(msg)
            if msg.startswith("Started "):
                starts += 1
                last_state = "running"
            elif exited:
                failures += 1
                exit_codes[exited["status"]] = exit_codes.get(exited["status"], 0) + 1
                last_state = "failed"
            elif counter:
                max_counter = max(max_counter, int(counter["n"]))
            elif msg.endswith("Start request repeated too quickly."):
                gave_up = True
                last_state = "failed"
            elif msg.startswith("Stopped "):
                last_state = "stopped"
        elif msg.startswith("ERROR "):
            text = msg.removeprefix("ERROR ")
            app_errors[text] = app_errors.get(text, 0) + 1
    return {
        "starts": starts,
        "failures": failures,
        "exit_codes": exit_codes,
        "max_restart_counter": max_counter,
        "gave_up": gave_up,
        "last_state": last_state,
        "app_errors": dict(sorted(app_errors.items(), key=lambda kv: -kv[1])),
    }
