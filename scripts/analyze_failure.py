"""Read-only failure classification; never execute failed-run content."""
import json
import os
import re
import subprocess
from pathlib import Path

RULES = (
    (r"not logged in|invalid_api_key|incorrect api key|secret is missing", "API認証", "OPENAI_API_KEY Secret と CODEX_API_KEY の割当を確認する。"),
    (r"insufficient_quota|insufficient quota|rate.limit|too many requests", "API利用制限", "API残高・利用上限・レート制限を確認する。"),
    (r"merge conflict|CONFLICT \(", "Git競合", "対象ブランチとmainの競合を解消する。"),
    (r"no matching distribution|resolutionimpossible|could not find a version", "依存関係", "Pythonバージョンと依存ライブラリの制約を確認する。"),
    (r"unhealthy|connection refused|pg_isready.*no response", "DB・サービス接続", "Docker healthcheck、DB接続先、起動ログを確認する。"),
    (r"ModuleNotFoundError|ImportError", "Python import", "依存関係、モジュール名、pytestのimportパスを確認する。"),
    (r"(?m)^\s*(?:I001|RUF\d+|UP\d+|E\d{3}|F\d{3})\b", "Ruff", "該当するlint規則を確認し、コードを修正する。"),
    (r"Missing tests directory|Missing test changes|Missing source changes", "実装差分不足", "Issueの実装範囲とCodexが生成したソース・テストを確認する。"),
    (r"ERROR collecting|collection error|errors? during collection", "pytest収集", "テストの構文・import・fixtureを確認する。"),
    (r"AssertionError|(?m:^\s*FAILED\s+tests/)", "テスト失敗", "失敗したassertionと受入条件を比較する。テストを弱めない。"),
    (r"permission denied|resource not accessible|403 forbidden", "権限", "Actionsのcontents・pull-requests・issues権限を確認する。"),
    (r"non-fast-forward|fetch first", "push競合", "リモートブランチの更新を確認し、force pushせず同期する。"),
    (r"artifact not found|no artifacts found|failed to upload", "Artifact", "Artifact名、保存処理、保持期間を確認する。"),
)

def classify(log):
    return [(name, advice) for pattern, name, advice in RULES
            if re.search(pattern, log, re.IGNORECASE)]

def gh(*args):
    return subprocess.run(["gh", *args], capture_output=True, text=True,
                          errors="replace", timeout=90, check=True).stdout

def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    run = event["workflow_run"]
    repo = os.environ["GITHUB_REPOSITORY"]
    run_id = int(run["id"])
    if run["name"] != "Codex Development" or run["conclusion"] != "failure":
        raise SystemExit("Unexpected workflow event")
    jobs = json.loads(gh("api", f"repos/{repo}/actions/runs/{run_id}/jobs?per_page=100"))["jobs"]
    failed = [j for j in jobs if j["conclusion"] == "failure"]
    lines = ["## 自動障害分析", "", f"対象Run: https://github.com/{repo}/actions/runs/{run_id}",
             "", "分析方式: ルールベース（OpenAI API未使用）", ""]
    for job in failed:
        # Escape untrusted names and never publish raw logs.
        name = re.sub(r"[^a-zA-Z0-9 _.-]", "?", job["name"])[:100]
        steps = [re.sub(r"[^a-zA-Z0-9 _.-]", "?", s["name"])[:100]
                 for s in job.get("steps", []) if s.get("conclusion") == "failure"]
        lines += [f"### Job: {name}", "失敗Step: " + (", ".join(steps) or "不明")]
        try:
            log = gh("run", "view", str(run_id), "--repo", repo, "--job", str(int(job["id"])), "--log-failed")
            matches = classify(log)
        except (subprocess.SubprocessError, OSError):
            matches = []
            lines.append("ログ取得失敗。Run画面を確認してください。")
        for category, advice in matches:
            lines.append(f"- 原因候補: {category}。修正提案: {advice}")
        if not matches:
            lines.append("- 原因未確定。失敗Stepのログと診断Artifactを確認し、個別調査する。")
    if not failed:
        lines.append("失敗Jobを取得できませんでした。Run画面で確認してください。")
    lines += ["", "自動修正・再実行・Mergeは行いません。原因候補は確定診断ではありません。"]
    report = "\n".join(lines)
    Path("failure-report.md").write_text(report, encoding="utf-8")
    match = re.fullmatch(r"Codex issue #([1-9][0-9]*)", run.get("display_title", ""))
    if not match or run.get("event") != "issue_comment":
        raise SystemExit("Cannot identify target issue safely")
    gh("issue", "comment", match.group(1), "--repo", repo, "--body-file", "failure-report.md")

if __name__ == "__main__":
    main()
