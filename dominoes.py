"""The partner domino game, played by computer.

One "hand" is one round: seven tiles each, play until someone goes out
("domino!") or nobody can play (a blocked game). A "match" is a run of hands
until one team gets its six love.

Rules follow the Jamaican partner game as written up on pagat.com and
gamerules.com (see data/rules/rules.md). Where island rules differ, the
difference is a setting here, not a different program.

Players sit 0, 1, 2, 3 in turn order. Partners sit opposite:
team 0 is players 0 and 2, team 1 is players 1 and 3.
"""
import random

# The 28 tiles of a double-six set, numbered 0 to 27.
TILES = [(a, b) for a in range(7) for b in range(a, 7)]
PIPS = [a + b for a, b in TILES]
IS_DOUBLE = [a == b for a, b in TILES]
DOUBLE_SIX = TILES.index((6, 6))


def team(player):
    return player % 2


# ---------------------------------------------------------------- strategies
# A strategy has two jobs: pick a tile to lead with (pose) when the table is
# empty, and pick a move once the table has two open ends.
# A move is (tile, side): side 0 plays on the left end, 1 on the right.

class Random:
    """Eeny Meeny: any legal tile, picked at random. Pure luck."""
    name = "Eeny Meeny"

    def lead(self, game, p):
        return game.rng.choice(game.hands[p])

    def move(self, game, p, moves):
        return game.rng.choice(moves)


class Heavy:
    """Heavy Hand: always gets rid of the biggest tile first, doubles on a tie.
    The thinking: if the game blocks, you want the fewest spots left."""
    name = "Heavy Hand"

    def lead(self, game, p):
        return max(game.hands[p], key=lambda t: (PIPS[t], IS_DOUBLE[t], game.rng.random()))

    def move(self, game, p, moves):
        return max(moves, key=lambda m: (PIPS[m[0]], IS_DOUBLE[m[0]], game.rng.random()))


class Uncle:
    """The Uncle: five sensible habits, written down as rules.
    - get rid of doubles early, because they only fit one number
    - keep control: leave open ends that you still hold more of
    - watch who knocks: leave the next opponent ends they have passed on
    - don't lock out your partner on numbers they have passed on
    - all else equal, drop heavy tiles
    """
    name = "The Uncle"

    def lead(self, game, p):
        hand = game.hands[p]

        def strength(t):
            a, b = TILES[t]
            same = sum(1 for u in hand if u != t and (a in TILES[u] or b in TILES[u]))
            return same + 2 * IS_DOUBLE[t] + PIPS[t] / 12 + game.rng.random() * 0.01
        return max(hand, key=strength)

    def move(self, game, p, moves):
        hand = game.hands[p]
        opp = game.voids[(p + 1) % 4]
        partner = game.voids[(p + 2) % 4]
        best, best_score = None, None
        for t, side in moves:
            new_ends = game.ends_after(t, side)
            score = 3.0 * IS_DOUBLE[t] + PIPS[t] / 12
            # control: tiles I keep that can follow on the new ends
            score += sum(1.0 for u in hand if u != t and (new_ends[0] in TILES[u] or new_ends[1] in TILES[u]))
            # the next opponent has knocked on these numbers before
            blocked = (new_ends[0] in opp) + (new_ends[1] in opp)
            score += 4.0 if blocked == 2 else 1.5 * blocked
            # my partner has knocked on these numbers before
            score -= 1.0 * ((new_ends[0] in partner) + (new_ends[1] in partner))
            score += game.rng.random() * 0.01
            if best_score is None or score > best_score:
                best, best_score = (t, side), score
        return best


STRATEGIES = {"random": Random, "heavy": Heavy, "uncle": Uncle}


# ---------------------------------------------------------------- one hand
class Game:
    def __init__(self, rng):
        self.rng = rng

    def ends_after(self, t, side):
        a, b = TILES[t]
        left, right = self.ends
        if side == 0:
            return (b if a == left else a, right)
        return (left, b if a == right else a)

    def legal_moves(self, p):
        left, right = self.ends
        moves = []
        for t in self.hands[p]:
            a, b = TILES[t]
            if a == left or b == left:
                moves.append((t, 0))
            if (a == right or b == right) and not (left == right):
                moves.append((t, 1))
        return moves

    def place(self, t, side):
        a, b = TILES[t]
        self.on_table[a] += 1
        self.on_table[b] += 1
        self.ends = self.ends_after(t, side)

    def play_hand(self, players, leader=None, hands=None):
        """Play one hand.

        players: four strategy objects, in seat order.
        leader:  the seat that poses with any tile; None means whoever holds
                 the double six must pose it.
        Returns a dict describing how the hand ended.
        """
        rng = self.rng
        if hands is None:
            deck = list(range(28))
            rng.shuffle(deck)
            hands = [deck[i * 7:(i + 1) * 7] for i in range(4)]
        self.hands = [list(h) for h in hands]
        self.voids = [set(), set(), set(), set()]
        self.on_table = [0] * 7

        if leader is None:
            leader = next(p for p in range(4) if DOUBLE_SIX in self.hands[p])
            first = DOUBLE_SIX
        else:
            first = players[leader].lead(self, leader)
        poser = leader
        self.hands[leader].remove(first)
        a, b = TILES[first]
        self.ends = (a, b)
        self.on_table[a] += 1
        self.on_table[b] += 1

        p = (leader + 1) % 4
        passes = 0
        turns = 1
        while True:
            moves = self.legal_moves(p)
            if not moves:
                self.voids[p].update(self.ends)
                passes += 1
                if passes == 4:
                    return self._blocked(poser, turns)
            else:
                passes = 0
                t, side = players[p].move(self, p, moves)
                left, right = self.ends
                # key bone: both ends hard (seven of eight copies out), different
                # numbers, and this tile is the only one that fits
                key_bone = (left != right and self.on_table[left] == 7
                            and self.on_table[right] == 7 and set(TILES[t]) == {left, right})
                self.hands[p].remove(t)
                self.place(t, side)
                turns += 1
                if not self.hands[p]:
                    return {"kind": "domino", "winner": p, "team": team(p),
                            "points": 2 if key_bone and not IS_DOUBLE[t] else 1,
                            "key_bone": key_bone and not IS_DOUBLE[t],
                            "poser": poser, "turns": turns}
            p = (p + 1) % 4

    def _blocked(self, poser, turns):
        counts = [sum(PIPS[t] for t in h) for h in self.hands]
        low = min(counts)
        lowest = [p for p in range(4) if counts[p] == low]
        teams = {team(p) for p in lowest}
        if len(teams) == 2:
            return {"kind": "tie", "winner": None, "team": None, "points": 0,
                    "key_bone": False, "poser": poser, "turns": turns}
        winner = lowest[0]
        return {"kind": "blocked", "winner": winner, "team": team(winner), "points": 1,
                "key_bone": False, "poser": poser, "turns": turns}


# ---------------------------------------------------------------- one match
def play_match(game, players, rule="reset", max_hands=5000):
    """Play hands until one team gets its six love.

    rule="reset"        Jamaica as on pagat.com: you need 6 points while the
                        other side has none. If the other side wins a hand the
                        score goes back to 0-0 and the double six poses next.
    rule="reset_keep"   Jamaica as on gamerules.com: same, but the side that
                        wins the hand keeps its point and leads the next hand.
    rule="first_to_six" Barbados as on outdoorafro.org: first team to win six
                        hands takes the match, whatever the other side has.
                        Each hand counts one, so no key bones.
    Returns (winning team, final score, number of hands, number of resets).
    """
    score = [0, 0]
    leader = None
    hands = 0
    resets = 0
    while hands < max_hands:
        h = game.play_hand(players, leader)
        hands += 1
        if h["team"] is None:          # tied hand: nothing scores, double six poses
            leader = None
            continue
        w = h["team"]
        pts = 1 if rule == "first_to_six" else h["points"]
        if rule == "first_to_six":
            score[w] += 1
            leader = h["winner"]
        elif score[1 - w] > 0:
            resets += 1
            if rule == "reset":
                score = [0, 0]
                leader = None
            else:
                score = [0, 0]
                score[w] = pts
                leader = h["winner"]
        else:
            score[w] += pts
            leader = h["winner"]
        if score[w] >= 6:
            return w, tuple(score), hands, resets
    return None, tuple(score), hands, resets


def make_players(team0, team1):
    """Seat strategy team0 at 0 and 2, team1 at 1 and 3."""
    a, b = STRATEGIES[team0](), STRATEGIES[team1]()
    return [a, b, a, b]


if __name__ == "__main__":
    import time
    g = Game(random.Random(1))
    for combo in [("random", "random"), ("uncle", "random"), ("heavy", "random")]:
        pl = make_players(*combo)
        t0 = time.time()
        wins = [0, 0, 0]
        for _ in range(20000):
            h = g.play_hand(pl)
            wins[2 if h["team"] is None else h["team"]] += 1
        print(combo, wins, f"{(time.time()-t0)/20000*1e3:.3f} ms/hand")
