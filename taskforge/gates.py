"""Validation gates G0-G7. All local gates run real pytest; no result is faked."""
from __future__ import annotations
import ast
import copy
import json
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from .grade import main as grade
from .models import GateResult, load_spec


def sh(cmd, cwd, timeout=900):
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, timeout=timeout)


def pytest_junit(repo: Path, targets: list[str], xml: Path, timeout=900):
    sh([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-q",
        f"--junitxml={xml}", *targets], repo, timeout)


def passing_ids(xml: Path) -> list[str]:
    ids = []
    for tc in ET.parse(xml).getroot().iter("testcase"):
        if any(c.tag in ("failure", "error", "skipped") for c in tc):
            continue
        parts = (tc.get("classname") or "").split(".")
        # tests.test_x or tests.test_x.TestClass
        i = next(k for k, p in enumerate(parts) if p.startswith("test_"))
        file = "/".join(parts[: i + 1]) + ".py"
        ids.append("::".join([file, *parts[i + 1:], tc.get("name")]))
    return sorted(ids)


def feature_ids(src: Path, repo: Path) -> list[str]:
    out = sh([sys.executable, "-m", "pytest", "--collect-only", "-q", "-p",
              "no:cacheprovider", "tests/test_feature_taskforge.py"], repo).stdout
    return sorted(l for l in out.splitlines() if l.startswith("tests/test_feature_taskforge.py::"))


def reset(repo: Path):
    sh(["git", "checkout", "-q", "--force", "."], repo)
    sh(["git", "clean", "-fdq", "-e", "*.egg-info"], repo)


def baseline(repo: Path, work: Path):
    """G0: full suite at the pinned commit; returns pass_to_pass ids."""
    reset(repo)
    xml = work / "baseline.xml"
    pytest_junit(repo, ["tests"], xml)
    ids = passing_ids(xml)
    return ids, GateResult(gate="G0 baseline green", passed=len(ids) > 1000, detail=f"{len(ids)} passing tests at base commit")


def added_symbols(patch: str) -> set[str]:
    """Top-level names and ``self.<attr>`` attributes introduced by a patch."""
    names, attrs, params = set(), set(), set()
    for line in patch.splitlines():
        if not line.startswith("+") or line.startswith("+++"):
            continue
        m = re.match(r"\+(?:def|class)\s+(\w+)", line)  # unindented: module level
        if m:
            names.add(m.group(1))
        m = re.match(r"\+([A-Za-z_][A-Za-z_0-9]*)\s*[:=]", line)
        if m and m.group(1).isupper():
            names.add(m.group(1))
        m = re.match(r"\+\s{8}self\.(\w+)(?:: [^=]+)?\s*=[^=]", line)
        if m and not m.group(1).startswith("_"):
            attrs.add("self." + m.group(1))
        m = re.match(r"\+ {4,8}(\w+): [^=]+ = [^,]+,$", line)
        if m and not m.group(1).startswith("_"):
            params.add("param:" + m.group(1))
    # attributes / new keyword parameters identify a feature only when no
    # module-level name does
    return names or attrs or params


def novelty(repo: Path, patch: str) -> GateResult:
    """G1: every top-level symbol the patch adds is absent from the base source."""
    reset(repo)
    base = "\n".join(p.read_text() for p in (repo / "src").rglob("*.py"))
    syms = added_symbols(patch)
    def exists(sym):
        if sym.startswith("self."):
            return re.search(rf"\b{re.escape(sym)}\b", base) is not None
        if sym.startswith("param:"):
            return re.search(rf"\b{sym[6:]}\b", base) is not None
        return re.search(rf"^(def|class)\s+{sym}\b|^{sym}\s*[:=]", base, re.M) is not None

    clash = sorted(x for x in syms if exists(x))
    return GateResult(gate="G1 novelty vs base", passed=bool(syms) and not clash,
                      detail=f"new symbols {sorted(syms)}; already present: {clash}")


def spec_lint(src: Path, patch: str) -> GateResult:
    """G2: instruction names every public symbol that the tests need."""
    s = load_spec(src)
    syms = {x for x in added_symbols(patch) if not x.startswith("_")}
    missing = sorted(x for x in syms if x.replace("self.", "").replace("param:", "") not in s.instruction)
    tests = (src / "test_feature.py").read_text()
    leaked = [l for l in patch.splitlines() if l.startswith("+") and len(l) > 40 and l[1:] in tests]
    return GateResult(gate="G2 spec complete / no solution leak", passed=not missing and not leaked,
                      detail=f"public symbols missing from instruction: {missing}; patch lines copied into tests: {len(leaked)}")


def run_task(repo, src, f2p, p2p, work, with_patch: bool, tag: str) -> float:
    reset(repo)
    if with_patch:
        r = sh(["git", "apply", str(src / "solution.patch")], repo)
        if r.returncode:
            raise RuntimeError(r.stderr)
    shutil.copy(src / "test_feature.py", repo / "tests" / "test_feature_taskforge.py")
    xml = work / f"{tag}.xml"
    pytest_junit(repo, ["tests"], xml)
    (repo / "tests" / "test_feature_taskforge.py").unlink()
    return grade(str(xml), _w(work, f"{tag}_f2p.json", f2p), _w(work, f"{tag}_p2p.json", p2p))


def _w(work, name, data):
    p = work / name
    p.write_text(json.dumps(data))
    return str(p)


def nop_oracle(repo, src, f2p, p2p, work, repeat=3):
    nop = run_task(repo, src, f2p, p2p, work, False, "nop")
    runs = [run_task(repo, src, f2p, p2p, work, True, f"oracle{i}") for i in range(repeat)]
    return [
        GateResult(gate="G3 nop reward == 0.0", passed=nop == 0.0, detail=f"reward={nop}"),
        GateResult(gate="G4 oracle reward == 1.0", passed=runs[0] == 1.0, detail=f"reward={runs[0]}"),
        GateResult(gate="G5 stability (oracle x%d)" % repeat, passed=all(r == 1.0 for r in runs), detail=f"rewards={runs}"),
    ]


# ---- G6 mutation testing on the lines the patch adds -----------------------
class _Mut(ast.NodeTransformer):
    def __init__(self, lines, target):
        self.lines, self.target, self.n = lines, target, 0

    where, what = None, ""

    def _hit(self, node):
        if getattr(node, "lineno", None) in self.lines:
            if self.n == self.target:
                self.n += 1
                self.where, self.what = node.lineno, type(node).__name__
                return True
            self.n += 1
        return False

    def visit_Compare(self, node):
        self.generic_visit(node)
        swap = {ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.Lt: ast.LtE, ast.LtE: ast.Lt,
                ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.In: ast.NotIn, ast.NotIn: ast.In,
                ast.Is: ast.IsNot, ast.IsNot: ast.Is}
        if type(node.ops[0]) in swap and self._hit(node):
            node.ops[0] = swap[type(node.ops[0])]()
        return node

    def visit_BinOp(self, node):
        self.generic_visit(node)
        swap = {ast.Add: ast.Sub, ast.Sub: ast.Add, ast.Mult: ast.Div, ast.FloorDiv: ast.Mult}
        if type(node.op) in swap and self._hit(node):
            node.op = swap[type(node.op)]()
        return node

    def visit_BoolOp(self, node):
        self.generic_visit(node)
        if self._hit(node):
            node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
        return node

    def visit_Constant(self, node):
        if isinstance(node.value, bool) and self._hit(node):
            return ast.copy_location(ast.Constant(value=not node.value), node)
        if isinstance(node.value, int) and not isinstance(node.value, bool) and self._hit(node):
            return ast.copy_location(ast.Constant(value=node.value + 1), node)
        return node


def added_lines(repo: Path) -> dict[str, set[int]]:
    out = sh(["git", "diff", "-U0"], repo).stdout
    res, cur = {}, None
    for line in out.splitlines():
        if line.startswith("+++ b/"):
            cur = line[6:]
            res[cur] = set()
        m = re.match(r"@@ -\S+ \+(\d+)(?:,(\d+))? @@", line)
        if m and cur:
            a, n = int(m.group(1)), int(m.group(2) or 1)
            res[cur].update(range(a, a + n))
    return res


def mutation(repo, src, work, limit=40) -> tuple[GateResult, list[dict]]:
    reset(repo)
    sh(["git", "apply", str(src / "solution.patch")], repo)
    lines = added_lines(repo)
    shutil.copy(src / "test_feature.py", repo / "tests" / "test_feature_taskforge.py")
    results = []
    for rel, ls in lines.items():
        if not rel.startswith("src/") or not rel.endswith(".py"):
            continue
        path = repo / rel
        original = path.read_text()
        k = 0
        while len(results) < limit:
            tree = ast.parse(original)
            m = _Mut(ls, k)
            tree = m.visit(tree)
            if m.n <= k:
                break
            path.write_text(ast.unparse(ast.fix_missing_locations(tree)))
            # same-size edits within one second would reuse stale bytecode
            shutil.rmtree(repo / "src" / "click" / "__pycache__", ignore_errors=True)
            r = subprocess.run([sys.executable, "-B", "-m", "pytest", "-p", "no:cacheprovider", "-q", "-x",
                                "tests/test_feature_taskforge.py"], cwd=repo, text=True,
                               capture_output=True, timeout=300)
            results.append({"file": rel, "mutant": k, "line": m.where, "change": m.what, "killed": r.returncode != 0})
            k += 1
        path.write_text(original)
    (repo / "tests" / "test_feature_taskforge.py").unlink()
    reset(repo)
    killed = sum(r["killed"] for r in results)
    rate = killed / len(results) if results else 0.0
    return GateResult(gate="G6 mutation kill-rate >= 80%", passed=rate >= 0.8,
                      detail=f"{killed}/{len(results)} killed ({rate:.0%}); survivors are logged in evidence"), results


def distinctness(srcs: list[Path]) -> GateResult:
    sets = {s.name: added_symbols((s / "solution.patch").read_text()) for s in srcs}
    names = list(sets)
    clashes = [(a, b) for i, a in enumerate(names) for b in names[i + 1:] if sets[a] & sets[b]]
    return GateResult(gate="G7 distinct tasks (no shared symbols)", passed=not clashes,
                      detail=f"{len(names)} tasks, shared-symbol pairs: {clashes}")


def passing_of(repo: Path, work: Path) -> list[str]:
    """Ids of the injected feature-test file that pass in the current tree."""
    xml = work / "feature_only.xml"
    pytest_junit(repo, ["tests/test_feature_taskforge.py"], xml)
    return passing_ids(xml)
