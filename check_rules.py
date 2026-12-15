"""Quick checks that the computer plays by the rules.

Usage:  python src/check_rules.py
Plays a few thousand hands and checks, after every move, that nothing odd
happened: no tile lost or played twice, every move fits the open end, a player
only passes when they really can't play, and blocked games are scored right.
"""
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dominoes as d


class Checked(d.Game):
    def place(self, t, side):
        left, right = self.ends
        a, b = d.TILES[t]
        end = left if side == 0 else right
        assert end in (a, b), "tile does not fit the end it was played on"
        assert t not in self.played, "tile played twice"
        self.played.add(t)
        super().place(t, side)

    def legal_moves(self, p):
        moves = super().legal_moves(p)
        left, right = self.ends
        fits = [t for t in self.hands[p] if left in d.TILES[t] or right in d.TILES[t]]
        assert bool(moves) == bool(fits), "pass/play mismatch"
        return moves

    def play_hand(self, players, leader=None, hands=None):
        self.played = set()
        h = super().play_hand(players, leader, hands)
        in_hands = [t for hand in self.hands for t in hand]
        on_table = len(self.played) + 1  # plus the pose
        assert on_table + len(in_hands) == 28, "tiles lost"
        assert sum(self.on_table) == 2 * on_table
        if h["kind"] == "domino":
            assert not self.hands[h["winner"]]
        else:
            counts = [sum(d.PIPS[t] for t in hand) for hand in self.hands]
            low = min(counts)
            if h["kind"] == "blocked":
                assert counts[h["winner"]] == low
            # nobody can play when a game is blocked
            left, right = self.ends
            assert not any(left in d.TILES[t] or right in d.TILES[t] for t in in_hands)
        return h


if __name__ == "__main__":
    g = Checked(random.Random(7))
    kinds = {}
    for combo in [("random", "random"), ("uncle", "heavy"), ("heavy", "uncle")]:
        pl = d.make_players(*combo)
        for i in range(5000):
            leader = None if i % 2 else i % 4
            h = g.play_hand(pl, leader)
            kinds[h["kind"]] = kinds.get(h["kind"], 0) + 1
            kinds["key bone"] = kinds.get("key bone", 0) + h["key_bone"]
    print("15,000 hands checked, all rules held:", kinds)
