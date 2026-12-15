# Method

## The game

Caribbean partner dominoes, as written up on pagat.com and gamerules.com (Jamaica) and
outdoorafro.org (Barbados). Full rules and the differences between them are in
`data/rules/rules.md`.

- Four players, two teams, partners opposite. Double-six set, seven tiles each, no drawing.
- Play matches either open end, or the player passes.
- A hand ends in a **domino** (someone plays their last tile) or a **block** (four passes in a row).
- A blocked hand goes to the team of the single player with the fewest spots. If the lowest
  count is tied between opponents, the hand is a tie and scores nothing.
- The first hand of a match, and any hand after a tie, starts with the double six. Otherwise
  the player who won the last hand poses with any tile.
- **Key bone:** going out with the only tile that fits two hard ends of different numbers
  scores 2 under the Jamaican rules.

`src/check_rules.py` plays 15,000 hands with three line-ups and checks after every move that no
tile is lost or played twice, every tile fits the end it was played on, nobody passes while
holding a tile that fits, and blocked hands go to the lowest count.

## The players

| Name | How it plays |
|---|---|
| Eeny Meeny | Any legal move, picked at random. Pure luck. |
| Heavy Hand | The biggest tile it can play. Doubles break ties. |
| The Uncle | Scores every legal move and plays the best one: +3 for a double, +1 for every tile it keeps that fits a new end, +4 if the next opponent has passed on both new ends (+1.5 for one), -1 for each new end its partner has passed on, plus the tile's spots / 12. Leads with the tile that shares numbers with most of its hand. |

The Uncle only uses what a player at the table can see: its own hand, the open ends, and who
passed on which numbers. It doesn't cheat and it doesn't count every tile played.

## The experiments (`src/simulate.py`)

| Experiment | Size | What it measures |
|---|---|---|
| A million hands | 1,000,000 hands, four random players, double six poses | How hands end, who calls domino, key bones |
| Strategy duel | 250,000 deals per pair of strategies, each played twice with teams swapped | Share of hands won. Playing each deal both ways ("duplicate") cancels out the luck of the deal |
| Matches | 100,000 matches for each of 4 line-ups under 3 rules (1.2 million) | Who wins the match, how many hands it takes, how often it ends 6-0 |
| Momentum | 500,000 hands in a row, winner poses next | How often the team that won the last hand wins the next |

Seeds are fixed, so every number can be reproduced. Win shares are of decided hands (ties
left out). The 95% margin of error on each duel share is about ±0.14 percentage points.

## The maths check (`src/analyse.py`)

Each match rule can also be written as a Markov chain: the state is the score (and who won the
last hand), and each hand moves the score with a fixed probability. Solving the chain gives the
exact chance of each result and the expected number of hands. `data/processed/maths_check.csv`
compares three versions:

1. **Fair coin.** Every hand 50-50.
2. **Coin plus momentum.** The team that won the last hand wins the next one with the measured
   momentum (57.2% for random play).
3. **Simulation.**

Under first to six, the six-love share is 3.1% for a fair coin, 6.1% with momentum and 6.1% in
the simulation. Under the six-in-a-row rules the momentum chain gets most of the way from the
coin (94 hands on average under pagat.com's rule) to the simulation (45). The rest is key bones,
which jump the score by two, and ties, which the chain leaves out.

## Limits

- Real players remember tiles, read their partner and play much better than random. The
  "random" team is a floor, not a typical player.
- The Uncle is one sensible set of habits. A stronger computer player would win more.
- Under the Jamaican rules a winning team may choose which partner poses. The code always lets
  the player who won pose.
- Rules differ by island and by table. Dominica's rules aren't in any written source I found.
