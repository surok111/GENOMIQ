"""Errors for the review queue. Messages stay free of clinical payloads."""


class ReviewNotFound(Exception):
    """No review item has this id."""


class ReviewConflict(Exception):
    """The review item is not open for this decision."""
