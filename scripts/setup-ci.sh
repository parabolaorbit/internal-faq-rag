#!/usr/bin/env bash
set -euo pipefail
python -m venv .venv
.venv/bin/python -m pip install anthropic pydantic-settings sentence-transformers psycopg[binary] pgvector pytest ruff==0.17.8
