class TextChunker:
    def __init__(
            self,
            chunk_size: int = 100,
            chunk_overlap: int = 0,
    ) -> None:
        if chunk_size <= 0:
            raise ValueError(
                "chunk_size must be greater than 0"
            )

        if chunk_overlap < 0:
            raise ValueError(
                "chunk_overlap must be greater than or equal to 0"
            )

        if chunk_overlap >= chunk_size:
            raise ValueError(
                "chunk_overlap must be less than chunk_size"
            )
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def split(
            self, 
            text: str
        ) -> list[str]:
        normalized_text = text.strip()

        if not normalized_text:
            return []

        step = (
            self.chunk_size
            - self.chunk_overlap
        )

        return [
            normalized_text[
                i : i + self.chunk_size
            ]
            for i in range(
                0,
                len(normalized_text),
                step,
            )
        ]

class ParagraphChunker:
    def split(self, text: str) -> list[str]:
        return [
            paragraph.strip()
            for paragraph in text.split("\n\n")
            if paragraph.strip()
        ]

import re

_HEADING_RE = re.compile(r"^#{1,6}\s+.*$")


class HeadingBulletChunker:
    """Adopted strategy (2026-12-10): heading prefix + bullet split.

    - Track the current Markdown heading and prepend it to every chunk
      produced under it (heading-only chunks are dropped).
    - Split bullet blocks into one chunk per top-level "- " bullet;
      indented sub-bullets stay with their parent bullet.
    - Keep any non-bullet lead-in lines of a block (the intro sentence)
      at the top of each bullet chunk from that block, so splitting
      does not starve a chunk of its context.
    - Merge chunks whose body (excluding the heading prefix) is
      shorter than ``min_chars`` into the following chunk of the same
      section (or the previous one when it is the last), so very
      short chunks do not compete on their own.
    """

    def __init__(self, min_chars: int = 30) -> None:
        if min_chars < 0:
            raise ValueError("min_chars must be greater than or equal to 0")
        self.min_chars = min_chars

    def split(self, text: str) -> list[str]:
        sections: list[list[str]] = []
        paragraphs: list[str] = []
        heading = ""

        def flush_section() -> None:
            if paragraphs:
                sections.append(self._section_chunks(heading, paragraphs))
                paragraphs.clear()

        for paragraph in ParagraphChunker().split(text):
            if _HEADING_RE.match(paragraph):
                flush_section()
                heading = paragraph
                continue
            paragraphs.append(paragraph)
        flush_section()

        chunks: list[str] = []
        for section in sections:
            chunks.extend(self._merge_short(section))
        return chunks

    def _section_chunks(self, heading: str, paragraphs: list[str]) -> list[str]:
        chunks: list[str] = []
        for index, paragraph in enumerate(paragraphs):
            has_bullets = any(
                line.startswith("- ") for line in paragraph.split("\n")
            )
            next_has_bullets = index + 1 < len(paragraphs) and any(
                line.startswith("- ")
                for line in paragraphs[index + 1].split("\n")
            )
            if not has_bullets and next_has_bullets:
                # Intro paragraph: keep it on each following bullet
                # chunk instead of emitting it on its own.
                continue
            bodies = self._split_bullets(paragraph)
            if has_bullets and index > 0:
                previous = paragraphs[index - 1]
                if not any(
                    line.startswith("- ") for line in previous.split("\n")
                ):
                    bodies = [previous + "\n" + body for body in bodies]
            for body in bodies:
                chunks.append(heading + "\n" + body if heading else body)
        return chunks

    @staticmethod
    def _split_bullets(paragraph: str) -> list[str]:
        lines = paragraph.split("\n")
        if not any(line.startswith("- ") for line in lines):
            return [paragraph]
        lead: list[str] = []
        parts: list[str] = []
        current: list[str] = []
        for line in lines:
            if line.startswith("- "):
                if current:
                    parts.append("\n".join(current))
                current = [line]
            elif current:
                current.append(line)
            else:
                lead.append(line)
        if current:
            parts.append("\n".join(current))
        intro = "\n".join(lead).strip()
        if intro:
            parts = [intro + "\n" + part for part in parts]
        return [part for part in parts if part.strip()]

    def _merge_short(self, section: list[str]) -> list[str]:
        if self.min_chars == 0:
            return section
        merged: list[str] = []
        pending: str | None = None
        for chunk in section:
            if pending is not None:
                chunk = pending + "\n" + self._body(chunk)
                pending = None
            if len(self._body(chunk)) < self.min_chars:
                pending = chunk
            else:
                merged.append(chunk)
        if pending is not None:
            if merged:
                merged[-1] = merged[-1] + "\n" + self._body(pending)
            else:
                merged.append(pending)
        return merged

    @staticmethod
    def _body(chunk: str) -> str:
        lines = chunk.split("\n", 1)
        if len(lines) == 2 and _HEADING_RE.match(lines[0]):
            return lines[1]
        return chunk
   