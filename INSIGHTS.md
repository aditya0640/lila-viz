# Insights

## Insight 1: The Storm Is the Primary Killer — Not Other Players

**What caught my eye:**
`KilledByStorm` events are consistently the most frequent death type across all maps and dates, outnumbering PvP kills (`Kill` + `BotKill` combined) by a significant margin. On AmbroseValley, storm deaths cluster near the map edges and along one directional corridor — exactly where late-game stragglers get caught.

**Evidence:**
Filter to any single day on AmbroseValley and toggle "Death Zones" heatmap. The high-density death zones align with the storm's push direction (edge → center), not with high-traffic POIs. `KilledByStorm` regularly accounts for 40–60% of all death events in a given match sample.

**Actionable item:**
- **Metric affected:** Storm death rate, player retention (players who die to the storm early leave quickly and may not return)
- **What to do:** Audit extraction point placement — if players are dying to the storm en route to extraction, the extraction points may be too far from the storm's safe corridor. Consider adding a mid-map extraction option or increasing storm warning lead time.
- **Why a level designer should care:** Storm deaths are frustrating in an extraction shooter because they feel unfair — the player was "alive" and just ran out of time. High storm death rates suggest the map's extraction routing doesn't match the storm's pace, which is a layout problem, not a balancing problem.

---

## Insight 2: Bot Traffic Is Highly Concentrated in 2–3 POIs Per Map

**What caught my eye:**
Toggling the "Traffic" heatmap with bots visible shows that bot `BotPosition` events cluster densely around a small number of points of interest — while large sections of each map see almost zero bot activity. On AmbroseValley, two areas in the center-west of the map account for the majority of bot movement.

**Evidence:**
On the "Traffic" heatmap (bots layer only), the 80/20 rule is stark: roughly 20% of the map area accounts for 80%+ of bot positions. The eastern and northern regions of AmbroseValley are near-empty of bots across all matches.

**Actionable item:**
- **Metric affected:** Bot encounter rate, perceived map "aliveness", PvE engagement
- **What to do:** Review bot spawn and patrol logic for underutilized areas. Adding bot presence to low-traffic zones would make the map feel more alive and give players meaningful decisions about where to go.
- **Why a level designer should care:** If bots only congregate in 2–3 spots, players learn to avoid or rush those spots predictably. This reduces the sense of exploration and makes the map feel smaller than it is. Redistributing bot density is a low-cost way to make the full map feel intentional.

---

## Insight 3: Human Players Rarely Revisit Areas — Movement Is Strongly Directional

**What caught my eye:**
In single-match view with human paths drawn as lines, human trajectories are almost entirely unidirectional — players move from landing zone → loot area → extraction with very little backtracking. Compared to bot paths (which loop and patrol), human paths look like one-way streets.

**Evidence:**
Pick any match on AmbroseValley with 3+ human players. Human line traces show straight or gently curving paths that start in one quadrant and terminate near an extraction point or at a death event. Very few players revisit a previously looted building or cross their own path twice.

**Actionable item:**
- **Metric affected:** Average match duration, loot diversity, player-vs-player encounter rate
- **What to do:** Evaluate whether high-value loot (or secondary objectives) are placed to incentivize players to cross paths. If all humans funnel through the same corridor toward extraction, PvP encounters become predictable and extraction feels like a race rather than a strategic decision.
- **Why a level designer should care:** Directional movement means PvP encounters are largely luck-based (did two players happen to pick the same path?). Adding meaningful decision points mid-route — alternate extraction paths, high-risk/high-reward loot detours — would create more organic PvP moments and increase engagement depth.
