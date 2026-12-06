#!/bin/bash
# Verifier. Runs in the same container as the agent (shared mode).
# Reward: 0.0 if any pass_to_pass test regresses, else the share of
# fail_to_pass tests that pass (1.0 = all). See grade.py.
set -u
mkdir -p /logs/verifier
cd /app
cp /tests/test_feature.py /app/tests/test_feature_taskforge.py
python -m pytest -p no:cacheprovider -q --junitxml=/logs/verifier/junit.xml \
    tests >/logs/verifier/pytest.log 2>&1
python /tests/grade.py /logs/verifier/junit.xml /tests/fail_to_pass.json \
    /tests/pass_to_pass.json > /logs/verifier/reward.txt
cat /logs/verifier/reward.txt
