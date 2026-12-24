import uuid
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Song:
    title: str
    artist: str
    duration_seconds: int
    song_id: str = field(default_factory=lambda: f"sng_{uuid.uuid4().hex[:8]}")


@dataclass
class Playlist:
    owner_id: str
    name: str
    playlist_id: str = field(default_factory=lambda: f"pls_{uuid.uuid4().hex[:8]}")
    songs: list[Song] = field(default_factory=list)
