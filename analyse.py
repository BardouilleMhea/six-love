"""Turn the simulation results into the numbers the essay quotes.

Usage:  python src/analyse.py
Run src/simulate.py first. Writes data/processed/findings.json and
data/processed/maths_check.csv.

It also does a pencil-and-paper check: if every hand were a fair coin toss,
what would the maths say? Then it puts the measured edges (posing, momentum,
strategy) into the same maths, to see whether they explain what the
simulation found. If the simple maths and the simulation agree, the
simulation is probably doing what we think it is doing.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"


# ------------------------------------------------------------ the maths
def solve_chain(states, step, start):
    """Absorbing Markov chain. step(state) -> list of (prob, next) where next is a
    state or "A"/"B" for a finished match. Returns P(A wins), expected hands and
    P(the match ends with the loser on zero)."""
    idx = {s: i for i, s in enumerate(states)}
    n = len(states)
    Q = np.zeros((n, n))
    winA = np.zeros(n)
    loveA = np.zeros(n)
    for s in states:
        for prob, nxt in step(s):
            if nxt in ("A", "B", "A0", "B0"):
                if nxt.startswith("A"):
                    winA[idx[s]] += prob
                if nxt.endswith("0"):
                    loveA[idx[s]] += prob
            else:
                Q[idx[s], idx[nxt]] += prob
    N = np.linalg.inv(np.eye(n) - Q)
    i = idx[start]
    return float((N @ winA)[i]), float((N @ np.ones(n))[i]), float((N @ loveA)[i])


def match_maths(rule, p_start=0.5, p_lead=0.5, p_trail=0.5):
    """p_start: chance team A wins a hand when the double six poses.
    p_lead:  chance A wins when A won the last hand (and poses).
    p_trail: chance A wins when B won the last hand (and poses)."""
    if rule in ("reset", "reset_keep"):
        states = ["start"] + [(t, k) for t in "AB" for k in range(1, 6)]

        def step(s):
            if s == "start":
                return [(p_start, ("A", 1)), (1 - p_start, ("B", 1))]
            t, k = s
            pa = p_lead if t == "A" else p_trail
            win_same = pa if t == "A" else 1 - pa
            nxt = ("A" if t == "A" else "B") + "0" if k == 5 else (t, k + 1)
            other = "B" if t == "A" else "A"
            back = "start" if rule == "reset" else (other, 1)
            return [(win_same, nxt), (1 - win_same, back)]
        return solve_chain(states, step, "start")

    # first to six: (A score, B score, who won last: None, "A" or "B")
    states = [(a, b, last) for a in range(6) for b in range(6) for last in (None, "A", "B")
              if not (a == 0 and b == 0 and last is not None) and not (last is None and (a or b))]

    def step(s):
        a, b, last = s
        pa = p_start if last is None else (p_lead if last == "A" else p_trail)
        out = []
        out.append((pa, ("A0" if b == 0 else "A") if a == 5 else (a + 1, b, "A")))
        out.append((1 - pa, ("B0" if a == 0 else "B") if b == 5 else (a, b + 1, "B")))
        return out
    return solve_chain(states, step, (0, 0, None))


# ------------------------------------------------------------ read the results
endings = pd.read_csv(P / "million_hands_endings.csv")
seats = pd.read_csv(P / "million_hands_who_goes_out.csv")
turns = pd.read_csv(P / "million_hands_turns.csv")
duel = pd.read_csv(P / "strategy_duel.csv")
summary = pd.read_csv(P / "matches_summary.csv")
momentum = pd.read_csv(P / "momentum.csv")
info = json.loads((P / "run_info.json").read_text())

total = int(endings["hands"].sum())
posing = endings.loc[endings["winner"] == "posing team", "hands"].sum()
decided = endings.loc[endings["winner"] != "nobody", "hands"].sum()
domino = endings.loc[endings["ending"].str.startswith("Domino"), "hands"].sum()
blocked = endings.loc[endings["ending"].str.startswith("Blocked,"), "hands"].sum()


def duel_share(a, b):
    r = duel[(duel["strategy"] == a) & (duel["against"] == b)].iloc[0]
    return float(r["win_share_of_decided"]), float(r["margin_95"])


def match(rule, a, b):
    r = summary[(summary["rule"] == rule) & (summary["team_a"] == a) & (summary["team_b"] == b)].iloc[0]
    return r


mom = momentum.set_index("strategy_all_four")
f = {
    "hands_simulated_million": total,
    "posing_team_win_share": posing / decided,
    "domino_share": domino / total,
    "blocked_won_share": blocked / total,
    "tie_share": 1 - domino / total - blocked / total,
    "key_bone_share_of_hands": info["million"]["key_bones"] / total,
    "poser_goes_out_share_of_dominoes": float(seats.set_index("seat").loc["the poser", "share_of_dominoes"]),
    "mean_tiles_played": float((turns["tiles_played"] * turns["hands"]).sum() / turns["hands"].sum()),
    "uncle_vs_random_hand_share": duel_share("The Uncle", "Eeny Meeny")[0],
    "heavy_vs_random_hand_share": duel_share("Heavy Hand", "Eeny Meeny")[0],
    "uncle_vs_heavy_hand_share": duel_share("The Uncle", "Heavy Hand")[0],
    "same_team_wins_next_random": float(mom.loc["Eeny Meeny", "same_team_wins_next"]),
    "same_team_wins_next_uncle": float(mom.loc["The Uncle", "same_team_wins_next"]),
}
for rule in ["reset", "reset_keep", "first_to_six"]:
    rr = match(rule, "Eeny Meeny", "Eeny Meeny")
    ur = match(rule, "The Uncle", "Eeny Meeny")
    hr = match(rule, "Heavy Hand", "Eeny Meeny")
    uu = match(rule, "The Uncle", "The Uncle")
    f[f"{rule}_random_mean_hands"] = float(rr["mean_hands"])
    f[f"{rule}_random_median_hands"] = int(rr["median_hands"])
    f[f"{rule}_random_p90_hands"] = int(rr["p90_hands"])
    f[f"{rule}_random_max_hands"] = int(rr["max_hands"])
    f[f"{rule}_uncle_match_win_share"] = float(ur["a_win_share"])
    f[f"{rule}_heavy_match_win_share"] = float(hr["a_win_share"])
    f[f"{rule}_you_beat_uncle_share"] = 1 - float(ur["a_win_share"])
    f[f"{rule}_uncle_mean_hands"] = float(ur["mean_hands"])
    f[f"{rule}_six_love_share_random"] = float(rr["six_love_share"])
    f[f"{rule}_six_love_share_uncle_v_random"] = float(ur["six_love_share"])
    f[f"{rule}_six_love_share_uncle_v_uncle"] = float(uu["six_love_share"])

# ------------------------------------------------------------ maths check
rows = []
c_rand = f["same_team_wins_next_random"]
c_unc = f["same_team_wins_next_uncle"]
u = f["uncle_vs_random_hand_share"]
for rule in ["reset", "reset_keep", "first_to_six"]:
    sim = match(rule, "Eeny Meeny", "Eeny Meeny")
    coin = match_maths(rule)
    mom_m = match_maths(rule, 0.5, c_rand, 1 - c_rand)
    rows.append({"rule": rule, "setup": "luck v luck", "model": "fair coin",
                 "a_win": coin[0], "mean_hands": coin[1], "six_love": coin[2]})
    rows.append({"rule": rule, "setup": "luck v luck", "model": "coin + winner poses next",
                 "a_win": mom_m[0], "mean_hands": mom_m[1], "six_love": mom_m[2]})
    rows.append({"rule": rule, "setup": "luck v luck", "model": "simulation",
                 "a_win": float(sim["a_win_share"]), "mean_hands": float(sim["mean_hands"]),
                 "six_love": float(sim["six_love_share"])})
    simu = match(rule, "The Uncle", "Eeny Meeny")
    coin_u = match_maths(rule, u, u, u)
    rows.append({"rule": rule, "setup": "Uncle v luck", "model": "Uncle wins each hand 61%",
                 "a_win": coin_u[0], "mean_hands": coin_u[1], "six_love": coin_u[2]})
    rows.append({"rule": rule, "setup": "Uncle v luck", "model": "simulation",
                 "a_win": float(simu["a_win_share"]), "mean_hands": float(simu["mean_hands"]),
                 "six_love": float(simu["six_love_share"])})
check = pd.DataFrame(rows)
check.to_csv(P / "maths_check.csv", index=False, float_format="%.4f")
f["coin_first_to_six_six_love"] = match_maths("first_to_six")[2]
f["coin_reset_keep_mean_hands"] = match_maths("reset_keep")[1]
f["coin_reset_mean_hands"] = match_maths("reset")[1]
f["momentum_reset_mean_hands"] = match_maths("reset", 0.5, c_rand, 1 - c_rand)[1]

(P / "findings.json").write_text(json.dumps(f, indent=2))
print(json.dumps(f, indent=2))
print(check.round(3).to_string(index=False))
