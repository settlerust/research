import json
import unittest
from collections import Counter
from pathlib import Path

from analysis.llm_arena_audit import entrant_key
from analysis.llm_arena_competition import participant_id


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

    def test_recorded_winners_follow_the_board_seats_and_publication_status(self):
        for asset, expected, published in (
            ("arena-opus-pair", {"opus-55-a": 4, "opus-55-b": 2, "expert-a": 2, "expert-b": 2}, False),
            ("arena-anthropic-alliances", {"opus-5": 5, "expert": 3, "opus-55": 2, "sonnet-5": 0}, False),
            ("llm-arena-expert-competition", {"glm": 6, "deepseek": 2, "kimi": 1, "expert": 1}, True),
        ):
            with self.subTest(asset=asset):
                data = json.loads((ASSETS / f"{asset}.json").read_text())
                self.assertEqual(len(data["rounds"]), 10)
                self.assertCountEqual([p["id"] for p in data["participants"]], expected.keys())
                wins = Counter()
                for game in data["rounds"]:
                    self.assertCountEqual(game["seats"], expected.keys())
                    self.assertEqual(game["outcome"]["status"], "completed")
                    self.assertEqual(game["replay"] is not None, published)
                    wins[game["seats"][game["outcome"]["winnerSeat"]]] += 1
                self.assertEqual(wins, Counter(expected))
