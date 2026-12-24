# Spotify — Low-Level Design (LLD)

## 1. UML Class Diagram
```mermaid
classDiagram
    direction LR
    class SpotifyService {
        +add_song(Song)
        +create_playlist(user_id, name) Playlist
        +play_playlist(user_id, playlist_id, PlaybackStrategy) Song
        +next_track(user_id) Song
    }
    class PlaybackStrategy {
        <<interface>>
        +order_tracks(list~Song~) list~Song~
    }
    class SequentialPlayback
    class ShufflePlayback
    PlaybackStrategy <|.. SequentialPlayback
    PlaybackStrategy <|.. ShufflePlayback
```

## 2. Runnable Code Layout (`23.spotify/src/`)
- [`src/models.py`](src/models.py), [`src/service.py`](src/service.py), [`src/main.py`](src/main.py), [`src/test_spotify.py`](src/test_spotify.py)
