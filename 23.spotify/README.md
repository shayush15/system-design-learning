# 23. Spotify (Music Streaming)

High-Level Design (HLD), Low-Level Design (LLD), and runnable Python code for **Spotify** supporting Songs, Artists, Albums, Playlists, Playback Queue (Sequential & Shuffle strategies), and Recently Played history.

## Contents
- [`hld.md`](hld.md) — Senior HLD guide (Ogg/AAC audio chunking + CDN edge delivery, DRM/signed URLs, playback state sync across devices, analytics pipeline)
- [`lld.md`](lld.md) — Senior LLD guide (UML diagram, `PlaybackStrategy` Sequential/Shuffle, PlayerState, Playlist)
- `src/` — Runnable Python 3.10+ implementation + tests (`models.py`, `service.py`, `main.py`, `test_spotify.py`)

## Run Locally
```bash
cd "23.spotify/src"
python main.py
python -B -m unittest discover -s . -p "test_*.py" -v
```
