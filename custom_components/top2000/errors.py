"""Errors of the Top 2000 integration."""


class Top2000Error(Exception):
    """Base class: anything that goes wrong while talking to or reading nporadio2.nl."""


class Top2000ApiError(Top2000Error):
    """A request failed (no connection, timeout, an error status)."""


class Top2000HttpError(Top2000ApiError):
    """The server answered with an error status."""

    def __init__(self, status: int, url: str) -> None:
        super().__init__(f"{url} answered HTTP {status}")
        self.status = status


class Top2000DataError(Top2000Error):
    """The server answered, but not with the data we expect."""


class Top2000VoteError(Top2000Error):
    """A vote cannot be added or removed. `code` is what the card gets to know why."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
