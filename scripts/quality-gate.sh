#!/usr/bin/env bash
set -euo pipefail
echo "STAGE: source and test presence"
test -d tests || { echo "Missing tests directory"; exit 1; }
git diff --cached --name-only HEAD -- src | grep -E '\.py$' >/dev/null || { echo "Missing source changes"; exit 1; }
git diff --cached --name-only HEAD -- tests | grep -E '\.py$' >/dev/null || { echo "Missing test changes"; exit 1; }
echo "STAGE: Ruff"
.venv/bin/python -m ruff check src tests
echo "STAGE: unit tests"
.venv/bin/python -m pytest -q tests --ignore-glob='*integration*' --junitxml=/tmp/development-unit.xml
echo "STAGE: integration tests"
.venv/bin/python -m pytest -q tests -k integration --junitxml=/tmp/development-integration.xml
echo "STAGE: test report validation"
.venv/bin/python - <<'PY'
import xml.etree.ElementTree as ET
for name in ("unit", "integration"):
    cases = ET.parse(f"/tmp/development-{name}.xml").findall(".//testcase")
    assert cases, f"No {name} tests collected"
    assert not any(c.find("skipped") is not None for c in cases), f"Skipped {name} tests"
PY
