"""PostgreSQL persistence for Day80 embeddings."""

import os
from dataclasses import dataclass
from math import isfinite

import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector


@dataclass
class VectorRecord:
    document_id: str
    chunk_id: str
    text: str
    embedding: list[float]


class VectorRepository:
    def __init__(self) -> None:
        self._url = os.environ["DATABASE_URL"]
        if not self._url.strip():
            raise ValueError("DATABASE_URL must not be empty")

    def initialize(self) -> None:
        with psycopg.connect(self._url) as conn:
            conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS faq_chunks (
                    document_id text NOT NULL,
                    chunk_id text NOT NULL,
                    body text NOT NULL,
                    embedding vector(384) NOT NULL,
                    PRIMARY KEY (document_id, chunk_id)
                )
            """)

    def save(self, record: VectorRecord) -> None:
        if not all(
            s.strip() for s in (record.document_id, record.chunk_id, record.text)
        ):
            raise ValueError("document_id, chunk_id and text must not be blank")
        if len(record.embedding) != 384 or not all(map(isfinite, record.embedding)):
            raise ValueError("embedding must contain 384 finite numbers")

        with psycopg.connect(self._url) as conn:
            register_vector(conn)
            conn.execute(
                """
                INSERT INTO faq_chunks (document_id, chunk_id, body, embedding)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (document_id, chunk_id) DO UPDATE
                SET body = EXCLUDED.body, embedding = EXCLUDED.embedding
            """,
                (
                    record.document_id,
                    record.chunk_id,
                    record.text,
                    Vector(record.embedding),
                ),
            )

    def get(self, document_id: str, chunk_id: str) -> VectorRecord | None:
        with psycopg.connect(self._url) as conn:
            register_vector(conn)
            row = conn.execute(
                """
                SELECT body, embedding FROM faq_chunks
                WHERE document_id = %s AND chunk_id = %s
            """,
                (document_id, chunk_id),
            ).fetchone()
            if row is None:
                return None
            return VectorRecord(document_id, chunk_id, row[0], row[1].to_list())
