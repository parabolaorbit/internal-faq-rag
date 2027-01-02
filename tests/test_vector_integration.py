import os
from uuid import uuid4

import psycopg
import pytest

from faq_rag.vector_repository import VectorRecord, VectorRepository


@pytest.fixture
def database():
    repo = VectorRepository()
    repo.initialize()
    doc = str(uuid4())
    try:
        yield repo, doc
    finally:
        with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
            conn.execute("DELETE FROM faq_chunks WHERE document_id = %s", (doc,))


def test_round_trip_and_update(database):
    repo, doc = database
    repo.initialize()
    assert repo.get(doc, "a") is None
    first = VectorRecord(doc, "a", "FAQ's 本文", [1.0] + [0.0] * 383)
    repo.save(first)
    assert VectorRepository().get(doc, "a") == first
    updated = VectorRecord(doc, "a", "更新", [0.0] * 383 + [1.0])
    repo.save(updated)
    assert repo.get(doc, "a") == updated
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        assert conn.execute(
            "SELECT count(*) FROM faq_chunks WHERE document_id = %s", (doc,)
        ).fetchone() == (1,)


def test_database_rejects_wrong_dimension(database):
    repo, doc = database
    with (
        pytest.raises(psycopg.DataError),
        psycopg.connect(os.environ["DATABASE_URL"]) as conn,
    ):
        conn.execute(
            "INSERT INTO faq_chunks (document_id, chunk_id, body, embedding) "
            "VALUES (%s, 'a', 'body', '[1,2]')",
            (doc,),
        )
    assert repo.get(doc, "a") is None
