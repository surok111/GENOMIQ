"""Persist one observation for one successful normalization link.

The caller owns the transaction. ``persist_observation`` does not commit.
An observation is inserted only while its link is ``SUCCEEDED``, and every
provenance column is copied from that link. A second insert for the same
link writes nothing. The row is then immutable. This function does not
supersede a link, and it does not write an evaluation, ``current_evaluation_id``,
or ``file_outcome``.
"""

from __future__ import annotations

import uuid

from psycopg.pq import TransactionStatus

from wes_wgs_schema.repository import Observation, get_observation, insert_observation


class ObservationError(RuntimeError):
    """The observation workflow refused the request or wrote nothing."""


def persist_observation(conn, *, observation_id: str, normalization_link_id: str) -> Observation:
    """Insert the one observation of a ``SUCCEEDED`` link.

    ``observation_id`` is supplied by the caller. The analysis, source allele,
    normalized variant, and parser execution are taken from the link. A link
    that is not ``SUCCEEDED`` is refused before an insert. A link that already
    has an observation is refused, and the stored row is left unchanged.
    """
    _require_open_transaction(conn)
    link_id = _uuid_text(normalization_link_id, "normalization_link_id")
    stored_id = _uuid_text(observation_id, "observation_id")
    link = _lock_link(conn, link_id)
    if link["normalization_status"] != "SUCCEEDED" or link["normalized_variant_id"] is None:
        raise ObservationError("observation provenance does not match the normalization link")
    if _observation_for_link(conn, link_id) is not None:
        raise ObservationError("a second insert for the same link")
    insert_observation(
        conn,
        Observation(
            stored_id,
            link["analysis_id"],
            link["source_allele_id"],
            link["normalized_variant_id"],
            link_id,
            link["parser_execution_id"],
        ),
    )
    stored = get_observation(conn, stored_id)
    if stored is None:
        raise ObservationError("observation provenance does not match the normalization link")
    return stored


def _require_open_transaction(conn) -> None:
    if conn.info.transaction_status != TransactionStatus.INTRANS:
        raise ObservationError(
            "observation persistence joins the caller's transaction and does not start or commit one"
        )


def _uuid_text(value: str, label: str) -> str:
    try:
        return str(uuid.UUID(str(value)))
    except (TypeError, ValueError, AttributeError) as exc:
        raise ObservationError(f"{label} is not a UUID") from exc


def _lock_link(conn, normalization_link_id: str) -> dict[str, str | None]:
    row = conn.execute(
        """
        SELECT analysis_id, source_allele_id, normalized_variant_id,
               parser_execution_id, normalization_status
        FROM wes_wgs.normalization_link
        WHERE normalization_link_id = %s
        FOR UPDATE
        """,
        (normalization_link_id,),
    ).fetchone()
    if row is None:
        raise ObservationError("normalization link does not exist")
    return {
        "analysis_id": str(row[0]),
        "source_allele_id": str(row[1]),
        "normalized_variant_id": None if row[2] is None else str(row[2]),
        "parser_execution_id": str(row[3]),
        "normalization_status": row[4],
    }


def _observation_for_link(conn, normalization_link_id: str) -> str | None:
    row = conn.execute(
        """
        SELECT observation_id
        FROM wes_wgs.observation
        WHERE normalization_link_id = %s
        """,
        (normalization_link_id,),
    ).fetchone()
    if row is None:
        return None
    return str(row[0])
