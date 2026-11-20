"""Schema and minimal clinical rows for disposable PostgreSQL tests.

``initialize_test_database`` executes ``SCHEMA_SQL`` and inserts one linked
group, gene, section, and pharmacogenomic row. It opens the database only
through ``connect_test_database``. It does not load the knowledge-base JSON.
"""

from __future__ import annotations

from psycopg.types.json import Json

from tests.postgres_isolation import connect_test_database

FIXTURE_GROUP_ID = 880000000001
FIXTURE_GENE_ID = 880000000001
FIXTURE_SECTION_ID = 880000000001
FIXTURE_PGX_ID = 880000000001
FIXTURE_SOURCE = "tim49-fixture"
FIXTURE_GENE_NAME = "TIM49GENE"
FIXTURE_DRUG = "tim49-fixture-drug"


def apply_test_schema(conn) -> None:
    """Create the canonical schema. Clinical tables are replaced on this connection."""
    from migrate_to_pg import SCHEMA_SQL

    with conn.cursor() as cur:
        cur.execute(SCHEMA_SQL)


def seed_test_kb(conn) -> None:
    """Insert the deterministic clinical rows the integration tests read."""
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO kb_groups (id, ord, group_name, source_file, intro, interactions)
            VALUES (%s, 0, %s, %s, '', %s)
            """,
            (FIXTURE_GROUP_ID, FIXTURE_SOURCE, FIXTURE_SOURCE, Json([])),
        )
        cur.execute(
            """
            INSERT INTO kb_genes (id, group_id, ord, gene_num, gene_name, header, intro)
            VALUES (%s, %s, 0, 1, %s, %s, '')
            """,
            (FIXTURE_GENE_ID, FIXTURE_GROUP_ID, FIXTURE_GENE_NAME, FIXTURE_GENE_NAME),
        )
        cur.execute(
            """
            INSERT INTO kb_sections (id, gene_id, ord, code, title, body_text)
            VALUES (%s, %s, 0, '', 'Notes', '')
            """,
            (FIXTURE_SECTION_ID, FIXTURE_GENE_ID),
        )
        cur.execute(
            """
            INSERT INTO kb_pgx (id, section_id, table_ord, row_ord, headers, row_data)
            VALUES (%s, %s, 0, 0, %s, %s)
            """,
            (
                FIXTURE_PGX_ID,
                FIXTURE_SECTION_ID,
                Json(["drug"]),
                Json({"drug": FIXTURE_DRUG}),
            ),
        )


def initialize_test_database():
    """Apply ``SCHEMA_SQL`` and the minimal fixture. Return the open connection."""
    conn = connect_test_database()
    try:
        apply_test_schema(conn)
        seed_test_kb(conn)
        conn.commit()
    except Exception:
        conn.rollback()
        conn.close()
        raise
    return conn
