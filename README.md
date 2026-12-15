# Six Love

Code and data behind **Six Love**, piece on [Filed Under Mhea](https://filedundermhea.substack.com). It plays
a million hands of Caribbean partner dominoes by computer to ask two questions: how often
does a six love really happen, and does strategy beat luck?
## What's in here

| Folder | What it holds |
|---|---|
| `src/dominoes.py` | The game: tiles, rules, the three computer players and whole matches |
| `src/check_rules.py` | Plays 15,000 hands and checks every move follows the rules |
| `src/simulate.py` | The Monte Carlo experiments (a million hands, the strategy duel, 1.2 million matches, momentum) |
| `src/analyse.py` | Works out every number in the essay, and checks the simulation against plain probability |
| `src/make_charts.py` | Draws the charts and the two pictures |
| `data/rules/rules.md` | The rules as written on each source, and how the code follows them |
| `data/sources.md` | Every source used, with links |
| `data/processed/` | The results. `matches.csv.gz` has every one of the 1.2 million matches |
| `notebooks/` | The whole analysis in one notebook, with plain-English notes |
| `charts/` | The charts and drawings used in the essay |

See [METHOD.md](https://github.com/BardouilleMhea/six-love/blob/main/METHOD.md) for how it all works.

## The short version

- **The team that poses wins 58% of hands**, even when nobody is thinking. The poser
  calls domino first 39% of the time. The last player in the turn order, 16%.
- **Three hands in four end in a domino.** About one in four is blocked. Ties happen
  in about 1 hand in 78. A key bone turns up in about 1 hand in 23.
- **Strategy beats luck, a little.** Dumping big tiles first (Heavy Hand) wins 51% of hands
  against random play. Five simple habits (The Uncle) win 61%.
- **A small edge becomes a big one over a match.** The Uncle wins 83% of first-to-six
  matches and 94% of six-in-a-row matches against random play, because the winner poses next
  and winning teams tend to keep winning (57% of the time with random play, 62% between two Uncles).
- **Six love under first to six:** 6% of matches between two random teams. A fair coin
  says 3%. The difference is the posing streak, and plain probability with the streak added
  gives the same 6.1%.
- **Six in a row (Jamaica):** half of all random matches are over in 33 hands, the average is
  45, one in ten goes past 99, and the longest took 569.
- **Beating the Uncle:** a random team wins 17% of first-to-six matches against him and 6% of
  six-in-a-row matches.

## How to run it

```bash
pip install -r requirements.txt
python src/check_rules.py   # about 10 seconds
python src/simulate.py      # 10 to 20 minutes on 4 cores; add --quick for a tenth of the size
python src/analyse.py       # findings.json and maths_check.csv
python src/make_charts.py   # draws charts/
```

Every run uses fixed seeds, so the numbers come out the same. Or open
`notebooks/six_love.ipynb`, which reads the saved results.

## Limits

- **Computer players are not people.** They don't read faces, count every tile or signal.
  The Uncle's five habits were written for this piece, not taken from a recorded expert.
- **Rules vary.** Three written versions are tested. Dominica's rules aren't written down
  anywhere I could find. Small house rules (five-double reshuffles, "sporting", replayed ties)
  are left out.
- **No photos.** Both pictures were drawn in code.

##
