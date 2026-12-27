import sys
import unittest
from pathlib import Path
from unittest.mock import patch


REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from plwatch.scrapers import premier_league as scraper  # noqa: E402

TEAMS = [
    {"id": 1, "name": "Hull City", "short_name": "HUL", "position": 9},
    {"id": 2, "name": "Liverpool", "short_name": "LIV", "position": 4},
    {"id": 3, "name": "Spurs", "short_name": "TOT", "position": 12},
]


def _fixture(kickoff, home, away, score, finished, provisional):
    return {
        "kickoff_time": kickoff,
        "team_h": home,
        "team_a": away,
        "team_h_score": score[0],
        "team_a_score": score[1],
        "started": score[0] is not None,
        "finished": finished,
        "finished_provisional": provisional,
    }


class TestBuildSnapshot(unittest.TestCase):
    def _liverpool(self, latest):
        fixtures = [
            _fixture("2020-12-19T17:30:00Z", 2, 3, (2, 1), True, True),
            latest,
            _fixture("2099-12-30T20:15:00Z", 3, 2, (None, None), False, False),
        ]

        def fetch(url):
            return {"teams": TEAMS} if url == scraper.BOOTSTRAP_URL else fixtures

        with patch.object(scraper, "_fetch_json", side_effect=fetch):
            teams = scraper.build_snapshot()["teams"]
        return next(team for team in teams if team["short_name"] == "LIV")

    def test_last_result_uses_provisionally_finished_match(self):
        for finished in (False, True):
            with self.subTest(finished=finished):
                team = self._liverpool(
                    _fixture("2020-12-26T17:30:00Z", 1, 2, (1, 1), finished, True)
                )
                self.assertEqual(team["last_result"], "D")
                self.assertEqual(team["last_opponent"], "Hull City")
                self.assertEqual(team["last_match_time_utc"], "2020-12-26T17:30:00Z")
                self.assertEqual(team["next_opponent"], "Spurs")

    def test_match_in_progress_is_not_a_result(self):
        team = self._liverpool(_fixture("2020-12-26T17:30:00Z", 1, 2, (1, 0), False, False))
        self.assertEqual(team["last_result"], "W")
        self.assertEqual(team["last_opponent"], "Spurs")


if __name__ == "__main__":
    unittest.main()
