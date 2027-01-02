import os
import re
import sys
from pathlib import Path

def redact(text):
    for name in ("CODEX_API_KEY", "OPENAI_API_KEY", "DATABASE_URL", "GH_TOKEN", "GITHUB_TOKEN"):
        value = os.environ.get(name)
        if value:
            text = text.replace(value, "[REDACTED]")
    text = re.sub(r"(?:sk-|gh[pousr]_|github_pat_)[A-Za-z0-9_-]{8,}", "[REDACTED]", text)
    return re.sub(r"(postgres(?:ql)?://)[^@\s]+@", r"\1[REDACTED]@", text)

if __name__ == "__main__":
    raw = Path(sys.argv[1]).read_text(errors="replace")
    safe = redact(raw)
    if "--patch" in sys.argv:
        if safe != raw:
            raise SystemExit("Potential secret: patch withheld")
        output = raw
    else:
        output = safe[-40000:]
    Path(sys.argv[2]).write_text(output, encoding="utf-8")
