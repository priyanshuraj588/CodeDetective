import networkx as nx

from .ast_parser import is_test


def resolve(parsed):
    nodes = {n["id"]: n for p in parsed for n in p["nodes"]}
    edges = []
    for p in parsed:
        root = p["nodes"][0]["id"]
        for src, target, kind, line in p["refs"]:
            first, *rest = target.split(".")
            alias = p["aliases"].get(first)
            candidates = [target]
            if kind in ("CALLS", "INHERITS"):
                candidates = [f"{src}.{target}", f"{root}.{target}"]
                if first in {"self", "cls"}:
                    candidates.insert(0, ".".join([src.rpartition(".")[0], *rest]))
                if alias:
                    candidates.insert(0, ".".join([alias, *rest]))
                candidates.append(target)
            dst = next((x for x in candidates if x in nodes), None)
            if kind == "IMPORTS" and not dst and target.rpartition(".")[0] in nodes:
                dst = target.rpartition(".")[0]
            if kind == "EXPOSES_API":
                dst = target
            edge = {
                "source": src,
                "target": dst or target,
                "type": kind,
                "line": line,
                "resolved": bool(dst),
            }
            edges.append(edge)
            if dst and kind == "CALLS" and is_test(nodes[src]["path"]):
                edges.append(dict(edge, type="TESTS"))
    return nodes, edges


def network(nodes, edges):
    g = nx.DiGraph()
    g.add_nodes_from(nodes)
    g.add_edges_from(
        (e["source"], e["target"]) for e in edges if e["resolved"] and e["target"] in nodes
    )
    return g


def impact(nodes, edges, target, depth, commits):
    g = network(nodes, edges).reverse()
    seeds = [
        k
        for k, n in nodes.items()
        if k == target
        or n["path"] == target
        or (
            target in nodes
            and nodes[target]["kind"] in ("module", "class")
            and k.startswith(target + ".")
        )
    ]
    if not seeds:
        raise ValueError("Unknown file or symbol")
    paths = nx.multi_source_dijkstra_path(g, seeds, cutoff=depth)
    affected = [
        dict(nodes[k], distance=len(v) - 1, trace=v) for k, v in paths.items() if k not in seeds
    ]
    changed = {nodes[k]["path"] for k in seeds}
    scores = {}
    for k in seeds:
        for test in nodes[k].get("covered_by", []):
            scores.setdefault(test, set()).add("coverage context")
    for n in affected:
        if is_test(n["path"]):
            scores.setdefault(n["path"], set()).add(f"dependency distance {n['distance']}")
    for c in commits:
        if changed.intersection(c["files"]):
            for f in c["files"]:
                if is_test(f):
                    scores.setdefault(f, set()).add("changed together " + c["hash"][:8])
    tests = sorted(
        [
            {
                "path": f,
                "reasons": sorted(r),
                "score": sum(
                    5 if x == "coverage context" else 3 if x.startswith("dependency") else 1
                    for x in r
                ),
            }
            for f, r in scores.items()
        ],
        key=lambda x: -x["score"],
    )
    return {
        "classification": "broad" if len(affected) >= 10 else "linked" if affected else "local",
        "files": sorted(changed | {n["path"] for n in affected}),
        "affected": affected,
        "tests": tests,
        "endpoints": [r for n in affected for r in n.get("routes", [])],
        "direct": sum(n["distance"] == 1 for n in affected),
        "limitations": "Static paths can miss runtime dispatch. Other tests may still matter.",
    }
