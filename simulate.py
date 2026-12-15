"""Run the Monte Carlo experiments and save the results to data/processed/.

Usage:  python src/simulate.py          (about 10 to 20 minutes on 4 cores)
        python src/simulate.py --quick  (a tenth of the size, for testing)

Every run uses fixed seeds, so the numbers come out the same every time.

1. A million hands      1,000,000 hands, all four players picking at random.
                        How do hands end, and does posing help?
2. Strategy duel        every strategy against every other, on the same deals
                        played twice with the teams swapped ("duplicate"), so
                        luck of the deal cancels out.
3. Matches              whole matches to six love under three island rules,
                        for luck against luck and luck against the Uncle.
4. Momentum             long runs of hands where the winner poses the next
                        one. How often does the same team win again?
"""
import json
import random
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dominoes as d

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "processed"
OUT.mkdir(parents=True, exist_ok=True)
QUICK = "--quick" in sys.argv
SCALE = 10 if QUICK else 1
WORKERS = 4


def chunks(total, seed, n=WORKERS * 4):
    size = total // n
    return [(seed * 1000 + i, size + (1 if i < total % n else 0)) for i in range(n)]


# ------------------------------------------------------------ 1. a million hands
def _million(args):
    seed, n = args
    g = d.Game(random.Random(seed))
    pl = d.make_players("random", "random")
    c = Counter()
    turns = Counter()
    for _ in range(n):
        h = g.play_hand(pl)  # double six poses, as in the first hand of a match
        poser = h["poser"]
        if h["kind"] == "tie":
            c["tie"] += 1
        else:
            same = h["team"] == d.team(poser)
            c[(h["kind"], "posing team" if same else "other team")] += 1
            if h["kind"] == "domino":
                seat = ["the poser", "next player", "poser's partner", "last player"][(h["winner"] - poser) % 4]
                c[("out", seat)] += 1
        c["key bone"] += h["key_bone"]
        turns[h["turns"]] += 1
    return c, turns


def million_hands():
    total = 1_000_000 // SCALE
    with Pool(WORKERS) as pool:
        parts = pool.map(_million, chunks(total, seed=1))
    c, turns = Counter(), Counter()
    for a, b in parts:
        c.update(a)
        turns.update(b)
    rows = []
    for kind, label in [("domino", "Domino! (someone goes out)"), ("blocked", "Blocked, lowest count wins")]:
        for side in ["posing team", "other team"]:
            rows.append({"ending": label, "winner": side, "hands": c[(kind, side)]})
    rows.append({"ending": "Blocked and tied", "winner": "nobody", "hands": c["tie"]})
    with open(OUT / "million_hands_endings.csv", "w") as f:
        f.write("ending,winner,hands,share\n")
        for r in rows:
            f.write(f"\"{r['ending']}\",{r['winner']},{r['hands']},{r['hands']/total:.5f}\n")
    with open(OUT / "million_hands_who_goes_out.csv", "w") as f:
        f.write("seat,hands,share_of_dominoes\n")
        out_total = sum(c[("out", s)] for s in ["the poser", "next player", "poser's partner", "last player"])
        for s in ["the poser", "next player", "poser's partner", "last player"]:
            f.write(f"{s},{c[('out', s)]},{c[('out', s)]/out_total:.5f}\n")
    with open(OUT / "million_hands_turns.csv", "w") as f:
        f.write("tiles_played,hands\n")
        for k in sorted(turns):
            f.write(f"{k},{turns[k]}\n")
    return {"hands": total, "key_bones": c["key bone"], "ties": c["tie"]}


# ------------------------------------------------------------ 2. strategy duel
def _duel(args):
    (seed, n), a, b = args
    rng = random.Random(seed)
    g = d.Game(rng)
    first, second = d.make_players(a, b), d.make_players(b, a)
    wins = Counter()
    for _ in range(n):
        deck = list(range(28))
        rng.shuffle(deck)
        hands = [deck[i * 7:(i + 1) * 7] for i in range(4)]
        # same deal twice: strategy a sits at team 0, then at team 1
        h1 = g.play_hand(first, None, hands)
        h2 = g.play_hand(second, None, hands)
        for h, a_team in [(h1, 0), (h2, 1)]:
            if h["team"] is None:
                wins["tie"] += 1
            elif h["team"] == a_team:
                wins["a"] += 1
            else:
                wins["b"] += 1
    return wins


def duels():
    deals = 250_000 // SCALE
    names = ["random", "heavy", "uncle"]
    rows = []
    with Pool(WORKERS) as pool:
        for a in names:
            for b in names:
                parts = pool.map(_duel, [(c, a, b) for c in chunks(deals, seed=hash((a, b)) % 997 + 2)])
                w = sum(parts, Counter())
                decided = w["a"] + w["b"]
                p = w["a"] / decided
                se = (p * (1 - p) / decided) ** 0.5
                rows.append((d.STRATEGIES[a].name, d.STRATEGIES[b].name, 2 * deals, w["a"], w["b"], w["tie"], p, 1.96 * se))
    with open(OUT / "strategy_duel.csv", "w") as f:
        f.write("strategy,against,hands,wins,losses,ties,win_share_of_decided,margin_95\n")
        for r in rows:
            f.write(f"{r[0]},{r[1]},{r[2]},{r[3]},{r[4]},{r[5]},{r[6]:.4f},{r[7]:.4f}\n")
    return rows


# ------------------------------------------------------------ 3. matches
def _matches(args):
    (seed, n), a, b, rule = args
    g = d.Game(random.Random(seed))
    pl = d.make_players(a, b)
    out = []
    for _ in range(n):
        w, score, hands, resets = d.play_match(g, pl, rule)
        out.append((w, score[0], score[1], hands, resets))
    return out


def matches():
    n_matches = 100_000 // SCALE
    setups = [("random", "random"), ("uncle", "random"), ("heavy", "random"), ("uncle", "uncle")]
    rules = ["reset", "reset_keep", "first_to_six"]
    path = OUT / "matches.csv"
    summary = []
    with Pool(WORKERS) as pool, open(path, "w") as f:
        f.write("rule,team_a,team_b,match,winner,score_a,score_b,hands,resets\n")
        for rule in rules:
            for a, b in setups:
                seed = 100 + rules.index(rule) * 10 + setups.index((a, b))
                parts = pool.map(_matches, [(c, a, b, rule) for c in chunks(n_matches, seed=seed)])
                res = [m for p in parts for m in p]
                for i, (w, sa, sb, hands, resets) in enumerate(res):
                    winner = "a" if w == 0 else ("b" if w == 1 else "none")
                    f.write(f"{rule},{a},{b},{i},{winner},{sa},{sb},{hands},{resets}\n")
                hands = sorted(r[3] for r in res)
                a_wins = sum(1 for r in res if r[0] == 0)
                six_love = sum(1 for r in res if r[0] is not None and min(r[1], r[2]) == 0)
                summary.append({
                    "rule": rule, "team_a": d.STRATEGIES[a].name, "team_b": d.STRATEGIES[b].name,
                    "matches": len(res), "a_win_share": a_wins / len(res),
                    "six_love_share": six_love / len(res),
                    "mean_hands": sum(hands) / len(hands), "median_hands": hands[len(hands) // 2],
                    "p90_hands": hands[int(len(hands) * 0.9)], "max_hands": hands[-1],
                })
                print(rule, a, b, summary[-1])
    with open(OUT / "matches_summary.csv", "w") as f:
        keys = list(summary[0])
        f.write(",".join(keys) + "\n")
        for s in summary:
            f.write(",".join(f"{s[k]:.4f}" if isinstance(s[k], float) else str(s[k]) for k in keys) + "\n")
    return summary


# ------------------------------------------------------------ 4. momentum
def _momentum(args):
    (seed, n), strat = args
    g = d.Game(random.Random(seed))
    pl = d.make_players(strat, strat)
    c = Counter()
    leader, last_team = None, None
    for _ in range(n):
        h = g.play_hand(pl, leader)
        if last_team is not None and h["team"] is not None:
            c["after a win"] += 1
            c["same team again"] += h["team"] == last_team
        leader = h["winner"]
        last_team = h["team"]
    return c


def momentum():
    n = 500_000 // SCALE
    rows = []
    with Pool(WORKERS) as pool:
        for strat in ["random", "uncle"]:
            parts = pool.map(_momentum, [(c, strat) for c in chunks(n, seed=50 + len(strat))])
            c = sum(parts, Counter())
            rows.append((d.STRATEGIES[strat].name, n, c["same team again"] / c["after a win"]))
    with open(OUT / "momentum.csv", "w") as f:
        f.write("strategy_all_four,hands,same_team_wins_next\n")
        for r in rows:
            f.write(f"{r[0]},{r[1]},{r[2]:.4f}\n")
    return rows


if __name__ == "__main__" and "--momentum-only" in sys.argv:
    print(momentum())
    sys.exit()

if __name__ == "__main__":
    info = {"quick": QUICK}
    info["million"] = million_hands()
    print("million hands done", info["million"])
    duels()
    print("duels done")
    matches()
    momentum()
    (OUT / "run_info.json").write_text(json.dumps(info, indent=2))
    print("all done")
