from unittest.mock import patch

import psycopg
import pytest

from faq_rag.vector_repository import VectorRecord, VectorRepository


@pytest.fixture
def repository(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://localhost/unit")
    return VectorRepository()


@pytest.mark.parametrize(
    "field,value",
    [
        ("document_id", ""),
        ("chunk_id", " "),
        ("text", "\n"),
        ("embedding", []),
        ("embedding", [0.0] * 383),
        ("embedding", [0.0] * 385),
        ("embedding", [float("nan")] * 384),
    ],
)
def test_invalid_input(repository, field, value):
    record = VectorRecord("doc", "1", "本文", [0.5] * 384)
    setattr(record, field, value)
    with patch("psycopg.connect") as connect:
        with pytest.raises(ValueError):
            repository.save(record)
        connect.assert_not_called()


def test_connection_failure(repository):
    with (
        patch("psycopg.connect", side_effect=psycopg.OperationalError("offline")),
        pytest.raises(psycopg.OperationalError, match="offline"),
    ):
        repository.save(VectorRecord("doc", "1", "本文", [0.5] * 384))


def test_read_vector(repository):
    from pgvector import Vector

    values = [0.25] * 384
    with (
        patch("psycopg.connect") as connect,
        patch("faq_rag.vector_repository.register_vector"),
    ):
        conn = connect.return_value.__enter__.return_value
        conn.execute.return_value.fetchone.return_value = ("本文", Vector(values))
        assert repository.get("doc", "1") == VectorRecord("doc", "1", "本文", values)
