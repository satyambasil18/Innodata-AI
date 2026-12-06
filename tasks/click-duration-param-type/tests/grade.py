"""Reward rule (copied into every task's tests/ dir).

usage: grade.py junit.xml fail_to_pass.json pass_to_pass.json  -> prints reward
Any pass_to_pass regression -> 0.0. Otherwise share of fail_to_pass passing.
"""
import json
import sys
import xml.etree.ElementTree as ET


def outcomes(path):
    res = {}
    for tc in ET.parse(path).getroot().iter("testcase"):
        cls = (tc.get("classname") or "").replace(".", "/")
        # classname is dotted module path (+ class); node id = file::[Class::]name
        parts = (tc.get("classname") or "").split(".")
        name = tc.get("name")
        bad = any(c.tag in ("failure", "error") for c in tc)
        skipped = any(c.tag == "skipped" for c in tc)
        res[(tuple(parts), name)] = "fail" if bad else ("skip" if skipped else "pass")
    return res


def key(nodeid):
    # parametrize ids may contain "::" and "/", so split them off first
    head, bracket, param = nodeid.partition("[")
    file, *rest = head.split("::")
    mod = file[:-3].replace("/", ".")
    name = rest[-1] + (bracket + param)
    return (tuple(mod.split(".") + rest[:-1]), name)


def main(junit, f2p_path, p2p_path):
    res = outcomes(junit)
    f2p = json.load(open(f2p_path))
    p2p = json.load(open(p2p_path))
    for t in p2p:
        if res.get(key(t)) == "fail" or key(t) not in res:
            return 0.0
    if not f2p:
        return 0.0
    ok = sum(1 for t in f2p if res.get(key(t)) == "pass")
    return ok / len(f2p)


if __name__ == "__main__":
    print(main(*sys.argv[1:4]))
