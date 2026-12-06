from __future__ import annotations
import json
import shutil
from pathlib import Path
import typer
from . import BASE_COMMIT
from . import agent as agent_stage
from . import gates, packager, pin
from .models import TaskReport, load_spec

app = typer.Typer(help="TaskForge - Coding Task Factory for pallets/click (team NexusAI)")
WORK = Path("work")


def slug_name(d: Path) -> str:
    return d.name


def _srcs(src: Path) -> list[Path]:
    return sorted(p for p in src.iterdir() if (p / "spec.json").exists())


@app.command()
def init(work: Path = typer.Option(WORK, help="working dir")):
    """Pin pallets/click at the fixed base commit and install it editable."""
    repo = pin.pin(work / "click")
    pin.run(["python", "-m", "pip", "install", "-q", "-e", str(repo), "pytest"])
    typer.echo(f"pinned {BASE_COMMIT} at {repo}")


@app.command()
def generate(
    src: Path = typer.Option(Path("tasks_src"), help="task sources (spec.json, solution.patch, test_feature.py)"),
    out: Path = typer.Option(Path("tasks"), help="where Harbor task dirs are written"),
    work: Path = typer.Option(WORK),
    use_agent: Path = typer.Option(None, "--draft-with-agent", help="JSON idea file: draft a NEW task with the Claude API first"),
):
    """Package every task source as a Harbor task (fail_to_pass / pass_to_pass computed from real runs)."""
    work = work.resolve()
    out = out.resolve()
    src = src.resolve()
    if use_agent:
        agent_stage.draft(json.loads(use_agent.read_text()), src / "task-new")
    work = work.resolve()
    work.mkdir(exist_ok=True)
    repo = pin.pin(work / "click")
    p2p, g0 = gates.baseline(repo, work)
    typer.echo(f"{g0.gate}: {g0.detail}")
    for s in _srcs(src):
        gates.reset(repo)
        # tests of the feature file that already pass at base are not fail_to_pass
        shutil.copy(s / "test_feature.py", repo / "tests" / "test_feature_taskforge.py")
        base_ok = set(gates.passing_of(repo, work))
        (repo / "tests" / "test_feature_taskforge.py").unlink()
        gates.reset(repo)
        # fail_to_pass = feature tests that pass with the patch
        gates.sh(["git", "apply", str(s / "solution.patch")], repo)
        shutil.copy(s / "test_feature.py", repo / "tests" / "test_feature_taskforge.py")
        f2p = [t for t in gates.feature_ids(s, repo) if t not in base_ok]
        (repo / "tests" / "test_feature_taskforge.py").unlink()
        gates.reset(repo)
        d = packager.package(s, out, f2p, p2p)
        typer.echo(f"packaged {d} ({len(f2p)} fail_to_pass, {len(p2p)} pass_to_pass)")


@app.command()
def validate(
    src: Path = typer.Option(Path("tasks_src")),
    out: Path = typer.Option(Path("tasks")),
    work: Path = typer.Option(WORK),
    evidence: Path = typer.Option(Path("evidence")),
    mutants: int = typer.Option(40, help="max mutants per task"),
):
    """Run gates G0-G7 locally (real pytest) and write evidence/report.json."""
    work = work.resolve()
    work.mkdir(exist_ok=True)
    repo = pin.pin(work / "click")
    evidence.mkdir(exist_ok=True)
    src, out = src.resolve(), out.resolve()
    p2p, g0 = gates.baseline(repo, work)
    srcs = _srcs(src)
    reports, muts = [], {}
    for s in srcs:
        spec = load_spec(s)
        patch = (s / "solution.patch").read_text()
        d = out / spec.slug
        packaged = (d / "tests" / "grade.py").read_text()
        if packaged != (Path(__file__).parent / "grade.py").read_text():
            raise typer.BadParameter(f"{slug_name(d)}: packaged grade.py is stale - run `taskforge generate` again")
        f2p = json.loads((d / "tests" / "fail_to_pass.json").read_text())
        rep = TaskReport(task=spec.slug, gates=[g0, gates.novelty(repo, patch), gates.spec_lint(s, patch)])
        rep.gates += gates.nop_oracle(repo, s, f2p, p2p, work)
        g6, m = gates.mutation(repo, s, work, mutants)
        rep.gates.append(g6)
        muts[spec.slug] = m
        reports.append(rep)
        typer.echo(f"{spec.slug}: " + ", ".join(f"{g.gate.split()[0]}={'ok' if g.passed else 'FAIL'}" for g in rep.gates))
    g7 = gates.distinctness(srcs)
    for r in reports:
        r.gates.append(g7)
    (evidence / "report.json").write_text(json.dumps([r.model_dump() for r in reports], indent=1))
    (evidence / "mutants.json").write_text(json.dumps(muts, indent=1))
    typer.echo(f"{g7.gate}: {g7.passed}")
    raise typer.Exit(0 if all(r.ok for r in reports) else 1)


@app.command()
def report(evidence: Path = typer.Option(Path("evidence"))):
    """Print a Markdown summary of evidence/report.json."""
    data = json.loads((evidence / "report.json").read_text())
    for r in data:
        typer.echo(f"\n### {r['task']}")
        for g in r["gates"]:
            typer.echo(f"- {'PASS' if g['passed'] else 'FAIL'} {g['gate']}: {g['detail']}")


if __name__ == "__main__":
    app()
