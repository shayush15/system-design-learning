import unittest
from service import SequentialPlayback, ShufflePlayback, SpotifyService


class TestSpotify(unittest.TestCase):
    def test_sequential_shuffle_and_history(self):
        svc = SpotifyService()
        songs = [svc.add_song(f"S{i}", "Artist", 180) for i in range(5)]
        pl = svc.create_playlist("u1", "Mix")
        for s in songs:
            svc.add_song_to_playlist(pl.playlist_id, s.song_id)

        first = svc.play_playlist("u1", pl.playlist_id, SequentialPlayback())
        self.assertEqual(first.title, "S0")
        self.assertEqual(svc.next_track("u1").title, "S1")
        self.assertEqual([s.title for s in svc.recently_played("u1")], ["S1", "S0"])

        shuf = svc.play_playlist("u1", pl.playlist_id, ShufflePlayback(seed=7))
        self.assertIn(shuf, songs)


if __name__ == "__main__":
    unittest.main()
