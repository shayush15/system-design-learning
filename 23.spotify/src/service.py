import random
import threading
from abc import ABC, abstractmethod
from collections import deque
from models import Playlist, Song


class PlaybackStrategy(ABC):
    @abstractmethod
    def order_tracks(self, songs: list[Song]) -> list[Song]:
        pass


class SequentialPlayback(PlaybackStrategy):
    def order_tracks(self, songs: list[Song]) -> list[Song]:
        return list(songs)


class ShufflePlayback(PlaybackStrategy):
    def __init__(self, seed: int | None = None):
        self._rng = random.Random(seed)

    def order_tracks(self, songs: list[Song]) -> list[Song]:
        copy = list(songs)
        self._rng.shuffle(copy)
        return copy


class SpotifyService:
    def __init__(self):
        self._lock = threading.Lock()
        self._songs: dict[str, Song] = {}
        self._playlists: dict[str, Playlist] = {}
        self._queues: dict[str, deque[Song]] = {}
        self._history: dict[str, list[Song]] = {}

    def add_song(self, title: str, artist: str, duration_seconds: int) -> Song:
        s = Song(title=title, artist=artist, duration_seconds=duration_seconds)
        with self._lock:
            self._songs[s.song_id] = s
        return s

    def create_playlist(self, owner_id: str, name: str) -> Playlist:
        p = Playlist(owner_id=owner_id, name=name)
        with self._lock:
            self._playlists[p.playlist_id] = p
        return p

    def add_song_to_playlist(self, playlist_id: str, song_id: str) -> None:
        with self._lock:
            pl = self._playlists[playlist_id]
            song = self._songs[song_id]
            pl.songs.append(song)

    def play_playlist(
        self,
        user_id: str,
        playlist_id: str,
        strategy: PlaybackStrategy | None = None,
    ) -> Song | None:
        strat = strategy or SequentialPlayback()
        with self._lock:
            pl = self._playlists[playlist_id]
            ordered = strat.order_tracks(pl.songs)
            q = deque(ordered)
            self._queues[user_id] = q
            if not q:
                return None
            first = q.popleft()
            self._history.setdefault(user_id, []).append(first)
            return first

    def next_track(self, user_id: str) -> Song | None:
        with self._lock:
            q = self._queues.get(user_id)
            if not q:
                return None
            nxt = q.popleft()
            self._history.setdefault(user_id, []).append(nxt)
            return nxt

    def recently_played(self, user_id: str) -> list[Song]:
        with self._lock:
            return list(reversed(self._history.get(user_id, [])))
