"""Evaluate chunking strategies on the 60-question golden set.

Corpus: eval/sample_manual.md (fictional expense manual).
Questions: eval/golden60.json (30 original + 30 paraphrase).
A hit at k means a chunk from the expected chapter appears in the
top-k retrieval results. The adopted strategy is
HeadingBulletChunker with retrieval k=5 (decided 2026-12-10);
acceptance: paraphrase Recall@1 >= 0.867 and Recall@5 = 1.000.

The Day80 4-question cases are kept in eval/day80_cases.json as
history and are no longer used for decisions.
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from faq_rag.chunker import HeadingBulletChunker, ParagraphChunker
from faq_rag.embedding_client import EmbeddingClient
from faq_rag.similarity import cosine_similarity

ROOT = Path(__file__).resolve().parent.parent
CHAPTER_RE = re.compile(r"第(\d+)章")


def chapter_of(chunk: str, fallback: int = 0) -> int:
    match = CHAPTER_RE.search(chunk.split("\n")[0])
    return int(match.group(1)) if match else fallback


def paragraph_chunks_with_chapter(text: str) -> list[tuple[int, str]]:
    chunks = []
    chapter = 0
    for paragraph in ParagraphChunker().split(text):
        match = CHAPTER_RE.search(paragraph)
        if paragraph.startswith("#") and match:
            chapter = int(match.group(1))
        chunks.append((chapter, paragraph))
    return chunks


def evaluate(client, chunks, questions):
    chunk_vectors = [(chapter, client.embed(text)) for chapter, text in chunks]
    ranks = []
    for question in questions:
        query_vector = client.embed(question["question"])
        scored = sorted(
            chunk_vectors,
            key=lambda item: cosine_similarity(query_vector, item[1]),
            reverse=True,
        )
        rank = next(
            (i + 1 for i, (chapter, _) in enumerate(scored)
             if chapter == question["expected_chapter"]),
            None,
        )
        ranks.append(rank)
    n = len(ranks)
    recall = lambda k: sum(1 for r in ranks if r and r <= k) / n
    mrr = sum(1 / r for r in ranks if r) / n
    return recall(1), recall(3), recall(5), mrr, ranks


def main() -> int:
    manual = (ROOT / "eval" / "sample_manual.md").read_text(encoding="utf-8")
    golden = json.loads((ROOT / "eval" / "golden60.json").read_text(encoding="utf-8"))
    client = EmbeddingClient()

    strategies = {
        "paragraph": paragraph_chunks_with_chapter(manual),
        "heading+bullet": [
            (chapter_of(chunk), chunk)
            for chunk in HeadingBulletChunker().split(manual)
        ],
    }
    for name, chunks in strategies.items():
        print(f"{name}: {len(chunks)} chunks")
        for set_name in ("original", "paraphrase"):
            r1, r3, r5, mrr, ranks = evaluate(client, chunks, golden[set_name])
            print(f"  {set_name:10s} R@1={r1:.3f} R@3={r3:.3f} R@5={r5:.3f} "
                  f"MRR={mrr:.3f} ranks={ranks}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
