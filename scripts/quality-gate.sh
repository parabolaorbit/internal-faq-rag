#!/usr/bin/env bash
set -euo pipefail
.venv/bin/python -m ruff check src tests
.venv/bin/python -m pytest -q --junitxml=/tmp/day81-tests.xml
.venv/bin/python - <<'PY'
import xml.etree.ElementTree as ET
root = ET.parse('/tmp/day81-tests.xml')
cases = root.findall('.//testcase')
assert cases, 'No tests collected'
assert not any(c.find('skipped') is not None for c in cases), 'Skipped tests are not allowed in this PoC'
assert any('integration' in c.get('classname','').lower() for c in cases), 'Expected integration test module'
PY
