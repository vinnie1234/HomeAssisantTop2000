from __future__ import annotations

from dataclasses import dataclass

from .coordinator import Top2000ChartCoordinator, Top2000NowPlayingCoordinator
from .track_history import TrackHistoryService
from .vote_book import VoteBook


@dataclass(frozen=True)
class Top2000Runtime:
    """Everything a config entry runs."""

    chart: Top2000ChartCoordinator
    now_playing: Top2000NowPlayingCoordinator
    history: TrackHistoryService
    votes: VoteBook
