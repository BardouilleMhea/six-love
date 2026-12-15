# The rules the simulation plays by

Read in December 2026. There is no single rulebook for Caribbean partner
dominoes. These are the written versions I could find, and how the code
(`src/dominoes.py`) follows them.

## The game everyone agrees on

- Four players, two teams. Partners sit opposite each other.
- A double-six set: 28 tiles, 7 each, none left over. No drawing.
- Each turn you play a tile that matches one of the two open ends, or you pass ("knock").
- A hand ends when someone plays their last tile ("domino!") or nobody can play (a blocked game).
- A blocked game goes to the team whose **single player** has the fewest spots left.
  If the lowest count is tied between two opponents, the hand is a tie and nobody scores.

Sources: [pagat.com, Jamaican and Caribbean Dominoes](https://www.pagat.com/domino/line/caribbean.html);
[gamerules.com, Jamaican and Caribbean Partner Dominoes](https://gamerules.com/rules/jamaican-and-caribbean-partner-dominoes/).

## Who poses

- First hand of a match: whoever holds the double six plays it ("poses").
- After that, the team that won the last hand leads with any tile. On pagat.com the
  team may agree which partner poses; on gamerules.com and in the Bajan write-up the
  player who won poses. **The code lets the player who won pose.**
- After a tied hand, the double six poses again.

## Where the islands split: what "six love" means

| Rule in the code | Where it's written | How a match is won |
|---|---|---|
| `reset` | pagat.com (Jamaica) | Reach 6 points while the other side has none. If the other side wins a hand, the score goes back to 0-0 and the double six poses. Every match ends six love. |
| `reset_keep` | gamerules.com | Same, but the side that won the hand keeps its point and leads. |
| `first_to_six` | outdoorafro.org, "Bajan Dominoes" | First team to win six hands takes the match. A six love is when the losers have none. |

A fourth source, jamaicansmusic.com, defines six love as when "one person or a
partner wins six games in a row", which matches the `reset` rules.

## Key bone (Jamaica)

If both open ends are "hard" (seven of the eight halves of that number are already
down) and they show different numbers, only one tile in the whole set fits. Going
out with it scores 2 points on pagat.com. The code scores this under the two
Jamaican rules. Under first to six every hand counts one.

## Left out

- Signals between partners. Talking about your tiles is not allowed in the Jamaican
  game, so the computer players don't.
- Reshuffling a hand with five doubles (pagat.com lists it for Haiti, not Jamaica).
- Optional "sporting" (choosing not to pose the double six) and replayed ties for
  escalating points, which pagat.com lists as variations.
