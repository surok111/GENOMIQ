"""Bounded byte reader for VCF text.

The reader accepts only a positive, capped read size. It never asks for the
rest of the stream, never materializes every line, and never builds a list of
the file. A line is
released from the buffer as soon as it has been returned. A line longer than
``MAX_LINE_BYTES`` is refused so a file with no newline cannot be held whole.
"""

from __future__ import annotations

import hashlib

CHUNK_BYTES = 65536
MAX_LINE_BYTES = 16 * 1024 * 1024


class UnboundedReadRefused(RuntimeError):
    """A caller asked for the rest of the stream in one read."""


class LineTooLong(RuntimeError):
    """One line exceeded the bounded buffer."""

    def __init__(self, limit: int) -> None:
        super().__init__(f"VCF line exceeds {limit} bytes")
        self.limit = limit


class CappedRaw:
    """File object that refuses an unbounded ``read`` and caps each request."""

    def __init__(self, raw, cap: int = CHUNK_BYTES) -> None:
        self._raw = raw
        self.cap = cap
        self.unbounded_reads = 0
        self.max_request = 0
        self.bytes_read = 0
        self._digest = hashlib.sha256()

    def read(self, size: int = -1) -> bytes:
        if size is None or size < 0:
            self.unbounded_reads += 1
            raise UnboundedReadRefused("unbounded read refused")
        self.max_request = max(self.max_request, size)
        if size > self.cap:
            size = self.cap
        block = self._raw.read(size)
        if block:
            self._digest.update(block)
            self.bytes_read += len(block)
        return block

    def drain(self) -> None:
        """Read any unread tail so the digest covers the whole upload."""
        while self.read(self.cap):
            pass

    def hexdigest(self) -> str:
        return self._digest.hexdigest()

    def close(self) -> None:
        self._raw.close()


class BoundedLineReader:
    """Yield one LF-terminated line at a time from a capped raw stream."""

    def __init__(self, raw, chunk: int = CHUNK_BYTES) -> None:
        self._raw = raw
        self._chunk = chunk
        self._buf = bytearray()
        self._eof = False
        self.max_buffer = 0
        self.bytes_consumed = 0

    def _fill(self) -> None:
        if self._eof:
            return
        block = self._raw.read(self._chunk)
        if not block:
            self._eof = True
            return
        self._buf.extend(block)
        self.bytes_consumed += len(block)
        self.max_buffer = max(self.max_buffer, len(self._buf))

    def next_line(self) -> tuple[bytes, bool] | None:
        """Return ``(payload, terminated)`` or ``None`` at a real EOF.

        ``terminated`` is true when the payload was ended by LF. A preceding
        CR is the CRLF separator and is not part of the payload. A bare CR
        does not end a line. The final unterminated tail is returned once
        with ``terminated`` false.
        """
        while True:
            newline = self._buf.find(b"\n")
            if newline >= 0:
                payload = bytes(self._buf[:newline])
                del self._buf[: newline + 1]
                if payload.endswith(b"\r"):
                    payload = payload[:-1]
                return payload, True
            if len(self._buf) > MAX_LINE_BYTES:
                raise LineTooLong(MAX_LINE_BYTES)
            if self._eof:
                if not self._buf:
                    return None
                payload = bytes(self._buf)
                self._buf.clear()
                return payload, False
            self._fill()

    def close(self) -> None:
        closer = getattr(self._raw, "close", None)
        if closer is not None:
            closer()
