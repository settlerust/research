import json
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from analysis.llm_arena_audit import ASTRA_SERIES, competition_games, digest, entrant_key, winner_seat
from analysis.llm_arena_competition import participant_id, verified_replay


ASSETS = Path(__file__).resolve().parents[1] / "content" / "assets"


class ArenaExhibitTests(unittest.TestCase):
    def test_explicit_seats_override_shared_configuration(self):
        model = dict(kind="llm", provider="anthropic", model="claude-opus-5-5")
        self.assertEqual(entrant_key(model), "anthropic:claude-opus-5-5")
        for seat in ("opus-55-a", "opus-55-b"):
            player = dict(model, entrantId=seat)
            self.assertEqual(entrant_key(player), f"seat:{seat}")
            self.assertEqual(participant_id(player), seat)
        self.assertEqual(entrant_key(dict(kind="expert", model="expert-ntuple")), "expert:expert-ntuple")
        self.assertEqual(entrant_key(dict(kind="llm", provider="baseten", model="original")), "original")

    def test_summary_requires_a_unique_winner(self):
        players = [dict(seat=0, name="Astra", entrantId="openai:astra"),
                   dict(seat=1, name="Expert", entrantId="expert:expert-ntuple")]
        for winner in ("Astra", "openai:astra"):
            self.assertEqual(winner_seat(dict(players=players, winner=winner)), 0)
        with self.assertRaises(ValueError):
            winner_seat(dict(players=players, winner="unknown"))
        players[1]["name"] = "Astra"
        with self.assertRaises(ValueError):
            winner_seat(dict(players=players, winner="Astra"))

    def test_only_december_excludes_the_two_games_with_lost_access(self):
        plan = dict(id=ASTRA_SERIES, games=[dict(ordinal=i, config=dict(id=str(i))) for i in range(1, 11)])
        state = dict(id=ASTRA_SERIES, games=[dict(id=str(i), status="completed" if i < 10 else "incomplete")
                                             for i in range(1, 11)])
        self.assertEqual([g["ordinal"] for g, _ in competition_games(plan, state)], list(range(1, 9)))
        self.assertEqual(len(competition_games(dict(plan, id="other"), dict(state, id="other"))), 10)
        state["games"][1]["status"] = "incomplete"
        with self.assertRaises(ValueError):
            competition_games(plan, state)

    def test_later_publication_requires_a_matching_compact_file(self):
        with TemporaryDirectory() as directory:
            viewer = Path(directory) / "game.viewer.parquet"
            public = Path(directory) / "game.parquet"
            viewer.write_bytes(b"viewer")
            public.write_bytes(viewer.read_bytes())
            self.assertEqual(verified_replay(viewer, public, "0" * 64), dict(sha256=digest(viewer), bytes=6))
            with self.assertRaises(ValueError):
                verified_replay(viewer, public, digest(viewer))
            public.write_bytes(b"changed")
            with self.assertRaises(ValueError):
                verified_replay(viewer, public, "0" * 64)

    def test_recorded_winners_follow_the_board_seats_and_publication_status(self):
        for asset, expected, published in (
            ("arena-astra-expert", {"astra-62": 5, "opus-56": 1, "glm-54": 1, "expert": 1}, True),
            ("arena-opus-pair", {"opus-55-a": 4, "opus-55-b": 2, "expert-a": 2, "expert-b": 2}, False),
            ("arena-anthropic-alliances", {"opus-5": 5, "expert": 3, "opus-55": 2, "sonnet-5": 0}, False),
            ("llm-arena-expert-competition", {"glm": 6, "deepseek": 2, "kimi": 1, "expert": 1}, True),
        ):
            with self.subTest(asset=asset):
                data = json.loads((ASSETS / f"{asset}.json").read_text())
                self.assertEqual(len(data["rounds"]), sum(expected.values()))
                if asset == "arena-astra-expert":
                    self.assertEqual([g["gameId"] for g in data["rounds"]],
                                     [f"{ASTRA_SERIES}-{n:02d}" for n in range(1, 9)])
                self.assertCountEqual([p["id"] for p in data["participants"]], expected.keys())
                wins = Counter()
                for game in data["rounds"]:
                    self.assertCountEqual(game["seats"], expected.keys())
                    self.assertEqual(game["outcome"]["status"], "completed")
                    self.assertEqual(game["replay"] is not None, published)
                    if published:
                        self.assertRegex(game["replay"]["sha256"], r"^[0-9a-f]{64}$")
                        self.assertGreater(game["replay"]["bytes"], 0)
                    wins[game["seats"][game["outcome"]["winnerSeat"]]] += 1
                self.assertEqual(wins, Counter(expected))
