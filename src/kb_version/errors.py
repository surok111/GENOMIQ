"""Publication and rollback errors. Messages do not include clinical payloads."""

from review_queue.errors import ReviewConflict


class VersionNotFound(Exception):
    """The requested knowledge-base version does not exist."""


class InvalidVersionId(Exception):
    """The supplied version argument is empty or not a version id."""


class SnapshotIntegrityError(Exception):
    """The snapshot has clinical records that cannot be assembled."""


class PublicationConflict(ReviewConflict):
    """The publication cannot proceed without risking a newer version."""
