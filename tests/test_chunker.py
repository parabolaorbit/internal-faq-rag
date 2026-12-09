from faq_rag.chunker import HeadingBulletChunker, ParagraphChunker

SAMPLE = """## 第1章 総則

- 精算できるのは業務上必要な支出に限る。
- 私的な支出は精算できない。

## 第2章 期限

申請の前提として、以下を守ること。

- 伝票は翌月1営業日までに起票すること。
- 期限に間に合わない場合は、事前に経理部へ連絡すること。
  - 連絡先は経理部の経費担当とする。
"""


def test_paragraph_chunker_splits_on_blank_lines():
    assert ParagraphChunker().split("a\n\nb\n\n") == ["a", "b"]


def test_heading_is_prepended_and_heading_only_chunks_dropped():
    chunks = HeadingBulletChunker(min_chars=0).split(SAMPLE)
    assert all(chunk.startswith("## 第") for chunk in chunks)
    assert not any(chunk.strip() in ("## 第1章 総則", "## 第2章 期限") for chunk in chunks)


def test_bullets_split_and_sub_bullets_stay_with_parent():
    chunks = HeadingBulletChunker(min_chars=0).split(SAMPLE)
    assert len(chunks) == 4
    assert "連絡先は経理部の経費担当とする" in chunks[-1]


def test_intro_sentence_is_kept_on_each_bullet_chunk():
    chunks = HeadingBulletChunker(min_chars=0).split(SAMPLE)
    chapter2 = [c for c in chunks if c.startswith("## 第2章")]
    assert all("申請の前提として" in c for c in chapter2)


def test_short_chunks_are_merged_within_the_section():
    text = "## 第1章 総則\n\n- 短い。\n- こちらは十分に長い本文を持つ箇条書きである。"
    chunks = HeadingBulletChunker(min_chars=30).split(text)
    assert len(chunks) == 1
    assert "短い" in chunks[0] and "十分に長い" in chunks[0]


def test_negative_min_chars_is_rejected():
    try:
        HeadingBulletChunker(min_chars=-1)
    except ValueError:
        return
    raise AssertionError("ValueError expected")
