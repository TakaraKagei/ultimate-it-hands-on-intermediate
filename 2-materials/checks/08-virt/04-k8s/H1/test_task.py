"""I01-VIRT-004-H1 のチェック内容（Kubernetes のマニフェストの書き方を読み取って確かめる）。"""

import re

import yaml

from helpers import TARGET, read


def objects():
    found = []
    for name in ("k8s/deployment.yaml", "k8s/service.yaml"):
        try:
            docs = list(yaml.safe_load_all(read(name)))
        except yaml.YAMLError as e:
            raise AssertionError(f"{name} が YAML として読めません（字下げを確かめよう）：{e}") from None
        found += [d for d in docs if isinstance(d, dict)]
    return found


def one(kind):
    items = [o for o in objects() if o.get("kind") == kind]
    assert items, f"kind: {kind} がありません"
    return items[0]


def deployment():
    d = one("Deployment")
    assert d.get("apiVersion") == "apps/v1", "Deployment の apiVersion は apps/v1 にしよう"
    return d


def pod_labels():
    return ((deployment().get("spec") or {}).get("template") or {}).get("metadata", {}).get("labels") or {}


def container():
    spec = ((deployment().get("spec") or {}).get("template") or {}).get("spec") or {}
    items = spec.get("containers") or []
    assert items, "spec.template.spec.containers に、コンテナを書こう"
    return items[0]


def port_matches(port, c):
    """probe や targetPort の port が、コンテナの 8000 番（または、その名前）を指しているか。"""
    names = {p.get("name") for p in c.get("ports") or [] if p.get("containerPort") == 8000}
    return port == 8000 or (isinstance(port, str) and port in names)


def test_1_いつも3つ動かす():
    spec = deployment().get("spec") or {}
    assert spec.get("replicas") == 3, f"replicas を 3 にしよう（今は {spec.get('replicas')}）"
    match = (spec.get("selector") or {}).get("matchLabels") or {}
    assert match, "selector.matchLabels で、どの Pod を数えるかを書こう"
    labels = pod_labels()
    assert all(labels.get(k) == v for k, v in match.items()), f"selector.matchLabels {match} と、template のラベル {labels} をそろえよう"


def test_2_手元で作ったイメージを使う():
    c = container()
    image = str(c.get("image", ""))
    assert image == "cafe-order-api:1.0", f"image は、kind に読み込んだ cafe-order-api:1.0 にしよう（今は {image or 'なし'}）。latest やタグなしは、何が動くか分からなくなる"
    policy = c.get("imagePullPolicy")
    assert policy in ("IfNotPresent", "Never"), "imagePullPolicy を IfNotPresent にしよう。Always だと、手元にしかないイメージを取りに行って失敗する"
    assert any(p.get("containerPort") == 8000 for p in c.get("ports") or []), "ports に containerPort: 8000 を書こう"


def test_3_元気かどうかを確かめる():
    c = container()
    for kind, why in (("readinessProbe", "準備ができた Pod にだけ、お客さまを回す"), ("livenessProbe", "固まった Pod を作り直す")):
        probe = c.get(kind) or {}
        get = probe.get("httpGet") or {}
        assert get, f"{kind} を httpGet で書こう（{why}）"
        assert get.get("path") == "/health", f"{kind} の path は /health にしよう"
        assert port_matches(get.get("port"), c), f"{kind} の port は、コンテナの 8000 番にしよう"


def test_4_使う量を決める():
    res = container().get("resources") or {}
    for part in ("requests", "limits"):
        values = res.get(part) or {}
        for key in ("cpu", "memory"):
            assert values.get(key), f"resources.{part}.{key} を書こう"

    def mib(v):
        m = re.fullmatch(r"(\d+)(Mi|Gi)", str(v))
        assert m, f"memory は 128Mi のように Mi か Gi で書こう（今は {v}）"
        return int(m.group(1)) * (1024 if m.group(2) == "Gi" else 1)

    assert mib(res["requests"]["memory"]) <= mib(res["limits"]["memory"]), "memory の requests は、limits 以下にしよう"


def test_5_Serviceで1つの入り口を作る():
    s = one("Service")
    spec = s.get("spec") or {}
    sel = spec.get("selector") or {}
    labels = pod_labels()
    assert sel, "Service の selector で、どの Pod に送るかを書こう"
    assert all(labels.get(k) == v for k, v in sel.items()), f"Service の selector {sel} を、Pod のラベル {labels} と合わせよう。合わないと、だれにも届かない"
    ports = spec.get("ports") or []
    assert ports and ports[0].get("port") == 80, "Service の port は 80 にしよう（http://order-api/ で届くように）"
    assert port_matches(ports[0].get("targetPort"), container()), "Service の targetPort は、コンテナの 8000 番にしよう"
