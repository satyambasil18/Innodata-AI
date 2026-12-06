"""Stage 'Package': render a Harbor task directory from a task source dir."""
from __future__ import annotations
import json
import shutil
from pathlib import Path
from jinja2 import Template
from . import BASE_COMMIT, BASE_REPO
from .models import load_spec

TASK_TOML = Template('''schema_version = "1.4"
artifacts = []

[task]
name = "nexusai/{{ s.slug }}"
version = "1.0.0"
description = "{{ s.title }} (pallets/click feature task)"
authors = []
keywords = [{% for t in s.tags %}"{{ t }}"{% if not loop.last %}, {% endif %}{% endfor %}]

[metadata]
author_name = "NexusAI TaskForge"
author_email = "unknown"
difficulty = "{{ s.difficulty }}"
category = "software_engineering"
tags = [{% for t in s.tags %}"{{ t }}"{% if not loop.last %}, {% endif %}{% endfor %}]
expert_time_estimate_min = 30.0
junior_time_estimate_min = 90.0
base_repo = "{{ repo }}"
base_commit = "{{ commit }}"
language = "python"
test_runner = "pytest"

[verifier]
timeout_sec = 900.0
environment_mode = "shared"
collect = []

[verifier.env]

[agent]
timeout_sec = 1800.0

[environment]
network_mode = "public"
build_timeout_sec = 900.0
os = "linux"
mcp_servers = []

[environment.env]

[solution.env]
''')

DOCKERFILE = Template('''FROM python:3.12-slim

RUN apt-get update && apt-get install -y --no-install-recommends git \\
    && rm -rf /var/lib/apt/lists/*

# Repository at the pinned base commit (click 8.5.1). Built once at image time;
# tests never need the network.
RUN git init /app && cd /app \\
    && git remote add origin {{ repo }} \\
    && git fetch --depth 1 origin {{ commit }} \\
    && git checkout -q {{ commit }} \\
    && git config user.email taskforge@example.com && git config user.name taskforge

WORKDIR /app
RUN pip install --no-cache-dir -e . pytest==8.4.1
''')

TEST_SH = '''#!/bin/bash
# Verifier. Runs in the same container as the agent (shared mode).
# Reward: 0.0 if any pass_to_pass test regresses, else the share of
# fail_to_pass tests that pass (1.0 = all). See grade.py.
set -u
mkdir -p /logs/verifier
cd /app
cp /tests/test_feature.py /app/tests/test_feature_taskforge.py
python -m pytest -p no:cacheprovider -q --junitxml=/logs/verifier/junit.xml \\
    tests >/logs/verifier/pytest.log 2>&1
python /tests/grade.py /logs/verifier/junit.xml /tests/fail_to_pass.json \\
    /tests/pass_to_pass.json > /logs/verifier/reward.txt
cat /logs/verifier/reward.txt
'''


def package(src: Path, out_root: Path, f2p: list[str], p2p: list[str]) -> Path:
    s = load_spec(src)
    out = out_root / s.slug
    if out.exists():
        shutil.rmtree(out)
    for d in ("environment", "solution", "tests"):
        (out / d).mkdir(parents=True)
    ctx = dict(s=s, repo=BASE_REPO, commit=BASE_COMMIT)
    (out / "task.toml").write_text(TASK_TOML.render(**ctx))
    (out / "instruction.md").write_text(f"# {s.title}\n\nRepository: `/app` (pallets/click, "
        f"commit `{BASE_COMMIT}`). Implement the feature below. Do not modify existing "
        f"tests; existing behaviour must keep working.\n\n{s.instruction}\n")
    (out / "environment" / "Dockerfile").write_text(DOCKERFILE.render(**ctx))
    shutil.copy(src / "solution.patch", out / "solution" / "solution.patch")
    (out / "solution" / "solve.sh").write_text(
        "#!/bin/bash\nset -e\ncd /app\ngit apply /solution/solution.patch\n")
    (out / "tests" / "test.sh").write_text(TEST_SH)
    shutil.copy(src / "test_feature.py", out / "tests" / "test_feature.py")
    shutil.copy(Path(__file__).parent / "grade.py", out / "tests" / "grade.py")
    (out / "tests" / "fail_to_pass.json").write_text(json.dumps(f2p, indent=1))
    (out / "tests" / "pass_to_pass.json").write_text(json.dumps(p2p))
    for f in ("solve.sh",):
        (out / "solution" / f).chmod(0o755)
    (out / "tests" / "test.sh").chmod(0o755)
    return out
