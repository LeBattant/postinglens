from sqlalchemy import Table, UniqueConstraint

from app.db.base import Base
from app.db.models import EMBEDDING_DIM, Chunk


def _leading_indexed_columns(table: Table) -> set[str]:
    """Columns that are the first column of some index, unique constraint or primary key.

    Postgres can use a multi-column index for lookups on its first column only.
    """
    leading = {next(iter(idx.columns)).name for idx in table.indexes}
    leading |= {
        next(iter(c.columns)).name for c in table.constraints if isinstance(c, UniqueConstraint)
    }
    leading |= {next(iter(table.primary_key.columns)).name}
    return leading


def test_every_foreign_key_column_is_indexed() -> None:
    # Unindexed FKs make joins, user-scoped queries and ON DELETE CASCADE scan whole tables.
    missing = [
        f"{table.name}.{fk.parent.name}"
        for table in Base.metadata.tables.values()
        for fk in table.foreign_keys
        if fk.parent.name not in _leading_indexed_columns(table)
    ]
    assert missing == []


def test_chunk_embedding_has_hnsw_cosine_index() -> None:
    table = Chunk.__table__
    assert isinstance(table, Table)
    (index,) = [i for i in table.indexes if i.name == "ix_chunks_embedding_hnsw"]

    assert index.dialect_options["postgresql"]["using"] == "hnsw"
    assert index.dialect_options["postgresql"]["ops"] == {"embedding": "vector_cosine_ops"}
    assert table.c.embedding.type.dim == EMBEDDING_DIM  # type: ignore[attr-defined]
