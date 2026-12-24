from service import ShufflePlayback, SpotifyService


def run_demo() -> None:
    print("=== Spotify Simulation ===")
    svc = SpotifyService()
    s1 = svc.add_song("Track One", "Artist A", 200)
    s2 = svc.add_song("Track Two", "Artist B", 180)
    pl = svc.create_playlist("u1", "Focus Coding")
    svc.add_song_to_playlist(pl.playlist_id, s1.song_id)
    svc.add_song_to_playlist(pl.playlist_id, s2.song_id)

    now_playing = svc.play_playlist("u1", pl.playlist_id, ShufflePlayback(seed=42))
    print("Now playing:", now_playing.title)
    print("Next:", svc.next_track("u1").title)
    print("History:", [s.title for s in svc.recently_played("u1")])


if __name__ == "__main__":
    run_demo()
