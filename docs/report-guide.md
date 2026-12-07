# The report, tab by tab

Each team's pages split into two:

- **Season setup** (admin only) — **Set up**, **Line set up** and
  **Handedness**. This is where you author; none of the analysis lives
  here. Everything saves to the site as you go.
- **Team Report** (what you publish from Season setup, at `<team address>/view`)
  — **Season**, a **Games** dropdown, **Film Clips**, **My clips**, **Player Analysis**,
  **Line Analysis**, **Thrower-Receiver Analysis**, **Field Analysis**, **Defense**,
  **Gender Analysis**, **Time Series**, **Advanced Stats**, and **Raw Data**.
  Read-only and mobile-friendly.

The admin also has a **Player Report Generator**: one player's report for
captains and coaches, never published (its section is after My clips).

The sections below walk through each tab; the heading says which one it's in.

**Clip links** (every ▶ timestamp) play the game video in a player docked at
the right of the screen (at the bottom, on a phone), beside the links, starting
at that moment; click another link to switch clips, ✕ to close. Drag the
player's inner edge (its left edge, or its top edge on a phone) to make it
bigger or smaller; it remembers the size. **Pop out ⧉** moves the video into a
window of its own that you can drag to another screen: while it's open, clip
links play there, and **Back into the page** returns it to the side.

**Film-room controls** sit under every game video — this clip player, its
pop-out, Field Analysis's video and the tagging page:

| Button | Key | Does |
|---|---|---|
| ⏮ | R | Back to the start of the clip (on the tagging page: the event's timestamp) |
| −5s / +5s | tap J / tap L, or Shift+← / Shift+→ | Jump back / forward 5 seconds |
| ◀◀ (hold) | hold J | Rewind — faster the longer you hold. YouTube can't play backwards, so it's a quick series of small jumps back |
| ▶▶ (hold) | hold L | Fast-forward at 2× (YouTube's fastest) |
| ‹ / › | < / > | Step one frame back / forward (pauses) |
| ⏯ | K | Play / pause |
| 0.25× … 2× | [ / ] | Playback speed |
| ⟲ Loop | O | Replay the 10 seconds from the clip's start, over and over |

Keys work whenever you're not typing in a box; if you've clicked into the
video itself, YouTube's own keys take over until you click back on the page. Ctrl/⌘-click one, or use **Open on YouTube** in the
player, to watch on YouTube instead — but YouTube may resume where you last
stopped watching that video rather than at the clip.
For the taggers' tagging page, see [the tagging guide](tagging.md).

## Set up  ·  *Season setup*

The configuration the Team Report reads from. None of it is in the
`.statto` file; it all saves to the site as you go.

- **Add newer Statto export** — stat'd more games? Export the whole team from
  Statto again and add it here, in any order. Video links, tags and lines stay
  with the right games (they're keyed to Statto's own game and pass IDs).
- **Export / Import all custom data** — everything you add on top of the
  report (tournament names, video links, player photos, curated lines, and
  every video tag) in one JSON file: an extra backup, or a way to copy a
  team's work into another team. **Import all custom data** replaces the
  matching data and reloads. (**Site settings → Download a backup** saves
  everything, the Statto export included.)

- **Tournaments** — name your tournaments and assign each game to one. This
  starts pre-filled from a date-based auto-grouping (games on the same or
  consecutive days), which you can rename, split, merge, or rebuild from
  scratch. These groups then appear in **every games filter** across the
  report: each tournament is a group header you can check/uncheck to select
  all its games at once, while still ticking individual games as before.
  Other tabs pick up tournament changes automatically the next time you
  click into them (no page reload needed) — a tab you haven't revisited
  since an edit keeps its current state until you do.
- **Games** — a table to assign each game's tournament, paste a single
  **video link** per game (which shows up as a **▶ Watch game** button on the
  game's own page, and plays inside the tagging page), and see how much of
  each game is tagged (`X/Y tagged`). **Share for tagging** puts a helper's
  name on a game in the tagging hub.
- **Defensive schemes** — the defences your team plays, which are the choices
  when tagging a defensive possession. Tick any of **Force forehand**, **Force
  backhand**, **Zone**, **Force middle** and **Force return**, and add as many
  of your own as you like (× removes one). Tagging pages already open pick up
  a change within about 20 seconds. Taking a scheme off the list doesn't touch
  possessions already tagged with it.
- **Player photos** — give each player a round avatar, two ways: upload one
  photo per player and crop it to a circle (drag to pan, slider to zoom), or
  **tag several at once from a single team photo** — upload one group shot,
  click each face to drop a circle, drag it to centre / drag its handle to
  resize, and pick the player's name from a dropdown. Each named circle is
  cropped to its own round avatar (each name maps to one face).

  Once set, a player's face shows up above their column in **Player
  Analysis**'s side-by-side comparison, and photos download as a ZIP from the
  **Raw Data** tab. Anyone without one just shows their name, so a
  half-photographed roster still reads consistently.
- **Publish the Team Report** — **Preview Team Report** opens the read-only
  report in a new tab so you can check it first; **Publish Team Report** puts
  it on the site at `<team address>/view`, for whoever has the team's viewer
  password (or anyone with the link, if you turn that password off). The Team
  Report is where the data and analysis live: every analysis tab (Season,
  Player, Line, Time Series, …), with no editing surfaces — no Set up, the tagged
  film becomes a read-only **Film Clips** browser, and Line
  Analysis shows the comparison without the curation controls. It's a
  **point-in-time snapshot** (stamped with its publish time in the footer), so
  publish again after you change anything.

  **Guided tours.** The Team Report — and only the Team Report — has a short
  walkthrough of each tab: a dimmed overlay highlights one element at a time
  with a short explanation and a Next button. Tours don't open by themselves;
  the **? Guide** button in the nav starts the current tab's. Steps whose target isn't there
  are dropped before the tour starts, so a game with no video link or no tagged
  film simply skips those steps rather than pointing at nothing. Arrow keys step
  through it, Esc or **Skip** closes it.

## Tagging a game  ·  *Tagging hub*

Open a game from the **Tagging hub** (helpers and the admin alike) and step
through its events on its field diagram and tag them, building a
richer, queryable film dataset on top of the raw Statto data.

- Move step-by-step with **← / →** (or Prev/Next) through
  every **pass**, **block**, **pull**, **defensive possession** and
  **opponent turnover**. The focused pass is highlighted on the field diagram
  while the rest of the point dims, so you always know exactly which one
  you're tagging.
- An **All events / All events except throws** toggle sits at the top. The
  second mode skips the routine passes (completed, non-scoring) and keeps
  everything else, which is far quicker to work through. It's purely a view
  filter — flip between the two freely without losing tags.
- **Pulls** open every defensive point: record **who pulled**, and click the
  field to mark **where the pull landed**. For a pull that went out, pick
  **Out-of-bounds (click the field where disc tapped in)** and click where it was
  brought into play: the spot snaps to the middle of the field, at the height
  you clicked (an out-of-bounds pull always comes to the middle). The pull
  stays tagged out-of-bounds, and its tap-in spot shows as a dashed amber ring
  rather than the teal landing marker.
- **Opponent turnovers** that weren't your blocks get their own step (Huck
  turnover / Throwing error / Receiver error). Statto records nothing for
  these, so they're inferred as opponent possessions you won the disc back
  from without a block.
- **Defensive possessions** are woven into the stepping in the right place:
  the opponent gets a new offensive possession each time they gain the disc
  (they receive your pull, or you turn it over), so a scrappy point can have
  several, and even a clean opponent hold shows up as its own step. Each one
  lets you tag your **Defensive scheme** for that possession, from the
  team's own list (see [Set up](#set-up----season-setup)). “Force forehand”
  and “Force backhand” are named from a right-handed thrower's perspective.
- Tag each pass with a few composable fields — **Hand** (backhand/flick/…),
  **Release** (forceside/breakside/…), **Distance** (reset/under/away/…),
  **Stall**, **Catch**, and, for turnovers, one or more **Turnover reasons**
  (checkboxes, not a single choice — a turnover can be both "Too far" and
  "Into doublecoverage" at once) — plus free-text notes. Blocks get their own
  **Block type**. Because these are separate fields rather than one flat
  label, questions compose ("inside flick turnovers", "% of turnovers that
  were around backhands").
- **Timestamps**: if the game has a video link (from Set up), the editor
  embeds the YouTube player — scrub to the moment and click **Grab current
  time**, or **Jump** back to a saved time. No link, or prefer to type it?
  Enter a timestamp as `mm:ss` manually.
- **Out of timeout**, on a pass, marks it as the first throw after a timeout
  we called (click again to clear). It shows with the pass's tags, can be
  filtered on in Query (Out of timeout: Yes / No), and is in the export as
  `filmTags.outOfTimeout`. On a defensive possession, **Opponent called timeout**
  marks that they called a timeout during it (filterable too; in the export
  as `oppTimeout` on that possession).
- **Edit**, on a pass or block, corrects the thrower and/or receiver, or who
  got the D, when Statto has it wrong. The panel shows the corrected names
  (and what Statto had); the published Team Report is rebuilt with the
  correction, so every stat credits the right player. Who pulled is the
  pull's own Puller field.
- **Ignore this event**, at the bottom of every event's tag panel, leaves an
  event out of everything: every stat (completion rates, the leaderboard,
  lines, …), tag counts, exports and the published Team Report. Use it for
  passes that are wrong or only there to make a Statto point add up. Ignoring
  an assist also drops the assist and goal; ignoring a turnover drops that
  turnover. **Stop ignoring this event** brings it back. Publish again for the
  Team Report to catch up.
- Tags save to the site event by event, so you see helpers' tags arrive as
  they work (and they see yours). They ride along when you **Publish the Team Report**. To bring in tags from an
  old helper's file, the admin uses **Upload tags** on that game's row in the hub. They key to Statto's stable pass IDs, so
  they survive adding newer exports as you log more games.
- To search the tags, use the Team Report's **Film Clips** tab (**Preview
  Team Report** shows the latest tags before you publish). Its **Query** covers **all five event kinds** — Passes, Blocks,
  Pulls, D-possessions and Opp turnovers — each with its own filters (pass
  outcome and tag fields; block type; pull landing and puller; defensive
  scheme; opponent-turnover type). Results are a clip list where each entry
  **deep-links to that moment in the game's video**. The summary is the share
  of every event of that kind in scope, so *Pulls + Landing = Out-of-bounds*
  reads directly as "X of Y pulls (Z%)", and for passes an **Outcome** filter
  re-scopes the denominator so *Outcome = Turnover, Release = Around, Hand =
  Backhand* reads as "X of Y turnovers (Z%)". A **Copy timestamp links**
  button grabs every result's video link at once (e.g. to paste into a
  scouting doc or share with players).

## Handedness  ·  *Season setup*

Which hand each player throws with: **Right** or **Left** per player (click
the chosen one again to clear it). Beside each player are up to three of their
throws that have a video timestamp, in games with a video link — each opens
the game's video at that moment, so anyone can check. Throws tagged Flick or
Backhand come first, since they show the hand most plainly. A player shows
"No timestamped throws yet" until someone tags one.

It isn't used by any stat yet. It's saved with the season, travels in the
published Team Report, and is in the Raw Data JSON export (`roster[].handedness`).

## Season  ·  *Team Report*

- Season W–L record, plus total cumulative point differential across every
  game
- A **Scoring Efficiency** panel with three ring gauges (Total / Offensive /
  Defensive) and a toggle between three ways of counting a "chance": **Per
  Point**, **Per Possession**, and **First Possession** (i.e. no
  turnover-and-recovery detours)
- A **Clutch Efficiency** table splitting hold rate / break rate / total
  scoring efficiency into **high-leverage** points (Leverage ≥ 7 — the
  moments closest to deciding the season's games) vs. everything else, so
  you can see whether performance actually holds up when it matters most
- A schedule grid — click any game card to jump straight to that game
- A sortable **season leaderboard** covering every tracked stat (see
  [Stat glossary](#stat-glossary) below), with:
  - A **games filter** so you can scope the leaderboard to any subset of
    games — or whole tournaments at once (see [Set up](#set-up----season-setup)) — instead
    of the whole season
  - **Download CSV** on every table
- **Turnovers by type** (once film is tagged) — our turnovers and the
  opponents' as pies by tagged reason, with their own games filter, and a
  **Turnover reasons by game** table showing whether each reason is going up
  or down from game to game

## Games (one page per game, reached via the Games dropdown)  ·  *Team Report*

- Score, opponent, and result
- A **▶ Watch game** button, if you've added a video link for this game on
  the [Set up](#set-up----season-setup) tab
Top to bottom: **Summary Statistics → Scoring Efficiency → Turnovers by
type → Point differential → the point log / field diagram / tagged events
columns → Clutch Efficiency → Box score.**

- **Turnovers by type** (once any of the game's turnovers is tagged): two
  donut charts. *Our turnovers* splits them by tagged turnover reason; a
  turnover can have more than one reason, so its slices count reasons. *Their
  turnovers* counts each of the opponent's turnovers once: our blocks by block
  type and their unforced errors by type. The five most common types each get
  a slice, the rest fold into Other, and untagged ones are a hatched **Not
  tagged** slice. Hover a slice for its count.

- A **Combined / Offensive points / Defensive points** toggle over the core
  box stats (completions, hucks, blocks, opponent turnovers, red-zone
  conversion), scoped to which side of the disc a point started on
- The same **Scoring Efficiency** ring gauges as the Season tab, scoped to
  this game
- An interactive **point-differential chart** — click any dot to jump to
  that point in the log below, with a colored strip beneath it showing each
  point's Leverage (same scale as the point log and the Thrower-Receiver
  heatmap), so you can see at a glance when the game actually got tense,
  independent of the score margin above it
- The same **Clutch Efficiency** table as the Season tab, scoped to this
  game's high- vs. low-leverage points
- A point-by-point log with real column headers (**#, Score, Result, Type,
  Line¹, Leverage²**) and two numbered footnotes underneath:
  - **Result** is **Clean hold / Dirty hold / Break / Opp hold / Broken**;
    click a row (or step through with **← / →**) to see the point play out
    in the field diagram beside it — kept out of the row itself so the table
    doesn't feel too busy. Every person who touched the disc gets an
    initialled circle at the spot they threw or caught from; the throws that
    decided the point (the assist and scorer, or the turnover) are ringed in
    gold
  - **Line** is which curated line (from Line Analysis) was on the field
    for that point — blank if you haven't assigned one, and it updates
    live if you curate lines later in the same session without needing to
    reload
  - **Leverage**, 0–10 and colored by the same scale as the
    Thrower-Receiver heatmap, is how much that specific point's outcome
    could swing the game's eventual result. A double-game-point scores a
    10; a point in an already-decided blowout scores near 0. It's modeled
    as a fair (50/50) race to this game's actual final winning score
    (retroactive by design, so it sidesteps soft-cap/hard-cap/win-by-2
    rules entirely), with a square-root reshape on top so a tied score
    with just a couple points left still reads as clearly high-stakes
    instead of getting compressed toward the bottom of the scale — see
    [Stat glossary](#stat-glossary) for the exact formula

- **Film tags.** Once a game has been tagged, the layout
  gains a third column — point log, field diagram, **Tagged events** — and
  until then nothing changes, so an untagged game looks exactly as it always
  did:
  - A dim **▶** next to a point's number means it has tagged film, so you
    can see at a glance how far tagging has got
  - The **Tagged events** column lists the selected point's tagged events in
    the order they happened (pull, defensive possessions, blocks, passes,
    opponent turnovers) with their tags and notes. Each event with a
    timestamp links straight to that moment in the game video, and a single
    **▶ Watch point** link at the top jumps to where the point starts
  - Tagged passes carry their tags into the diagram's existing hover
    tooltip, and a tagged **pull** shows where it landed as a teal marker —
    the only two things actually drawn on the field, to keep it uncluttered
  - Everything degrades on its own: no video link means timestamps show as
    plain text instead of links, a point with one tagged pass shows just that
    one row, and a point with none shows a quiet placeholder (so the diagram
    never jumps between layouts as you step through). On narrower screens the
    column drops to a full-width row beneath the other two

  Use the **← / →** arrow keys to step through points (and,
  for multi-possession
  points, through each possession in order) without touching the mouse
- An interactive **field diagram** for the selected point:
  - USAU-dimensioned pitch (70×40 yd, 20 yd endzones, brick marks shown)
  - Pass routes color-coded (white = completed, gold = the scoring assist,
    red dashed = turnover — ending in an ✕ for a throwaway or a hollow
    circle for a drop), hover any line to see who threw to whom
  - Small "Poss 1 / Poss 2…" tabs for points with more than one possession
    — the focused possession renders in full color, the rest fade to thin
    ghost lines
  - Three initials bubbles marking the final throw sequence of the point
    (2nd assist/earlier throw → assist/turnover thrower → scorer/intended
    target)
  - A lineup strip showing all 7 players on the field for that point, each
    with their cumulative points played in the game so far
- A sortable **box score** for the game (Download CSV available here too)

## Player Analysis  ·  *Team Report*

Pick 1–7 players (and, separately, which games to include) to compare
side by side:

- **Season Totals** — games, points played, high-leverage points played,
  touches, goals, assists, blocks, turnovers, plus/minus, and five
  scoring-efficiency stats scoped to that player specifically (see
  [Stat glossary](#stat-glossary) for what "high-leverage" means)
- **Efficiency & Averages** — a Thrower/Receiver toggle switches between
  completion rates and reception rates, huck stats, assist stats, and a
  set of per-game and per-pass averages (see [Stat glossary](#stat-glossary))
- **Directions** — a rose diagram per player showing which direction they
  tend to throw toward and receive from, throws and receptions side by
  side; wedge length shows relative frequency in that direction, and hover
  a wedge for the exact count
- **Connections** — a dual-Sankey per player: the top 7 people who throw
  to them on the left, the top 7 people they throw to on the right, each
  connection split into green (completed) and red (incomplete) segments;
  hover any ribbon or name's bar for the exact throw/completion counts
- **Impact Map** — one mini field diagram per selected player, with a
  shared filter for which category of throw to show (All throws, Assist
  attempts, Huck attempts, Throwing errors, Receiving errors, Blocks — "All
  throws" is exclusive with the rest, the others can be combined)
- **From the film** (once passes are tagged) — each player's completion rate
  by hand, release, distance and throw group (backhands, flicks, hammers &
  scoobers, break throws, hucks, resets), their tagged turnover reasons and
  drops, with ▶ links to those turnovers in the video

## Line set up / Line Analysis  ·  *Season setup + Team Report*

> **Split across the two artifacts.** *Curating* lines — the point picker and
> naming below — lives on the **Line set up** tab of Season setup. *Comparing*
> them — the side-by-side table, scoring efficiency, and field diagrams — lives on
> the **Line Analysis** tab of the published Team Report. Both share the machinery
> described here; the editor shows the builder + rosters, the Team Report shows
> the read-only comparison.

Compares specific 7-person lineups ("lines") the way Player Analysis compares
individual players — useful for questions like "which line is best in the
red zone" or "which line gets the most blocks." A line isn't something
Statto tracks directly, so setting one up walks you through building it:

A toggle at the top switches between **Across Tournaments** (one pool of
lines for the whole season) and **Within Tournament** (pick 1-to-all
tournaments — the ones you defined on the [Set up](#set-up----season-setup) tab, each with
its own independently detected/named lines). Tournament names and
game assignments are managed on the Set up tab now, not here. This
matters because rosters can differ a lot tournament to tournament: a
within-tournament line stays specific to that weekend's roster, and since
each tournament's lines are tracked separately rather than merged, you can
still put e.g. "O-line @ Jul 10-11" and "O-line @ Jul 17-18" side by side in
the comparison table to see how that line's performance changed weekend to
weekend.

The tab itself walks through the workflow with numbered instructions, but in
short:

1. **Pick points in a visual matrix** — every point in scope is a row (game
   by game, point by point), every player who appears in any of them is a
   column, with a dot marking who was on the field. The biggest group of
   points that look like a recurring lineup comes **pre-checked** — review
   it, checking or unchecking rows as needed. Click a player's column to
   filter down to just the points featuring them (stack a few clicks to zero
   in on an exact combination); click a row's checkbox — or shift-click for
   a range — to adjust the selection, with a "select all visible" box for
   grabbing everything currently filtered in at once
2. **Assign or create** — with points selected, either add them to an
   existing line or type a name and create a new one, right from a bulk
   action bar under the grid; an **Unassign** button removes points from
   whatever line currently owns them
3. **Repeat** — once a group is saved, it drops out of the (default
   unassigned-only) grid and the next-biggest recurring group is
   automatically pre-checked in its place, so confirming groups one after
   another converges toward just the one-off points. Flip **"Show all"** any
   time to bring already-assigned points back into view for editing
4. **See who's on each line** — a **Line rosters** section (above the
   comparison) gives every named line its own card listing everyone who
   played on it and the share of that line's points they were on the field
   for (e.g. *86% · 12/14*), sorted most-present first. A player who appears
   on more than one of the shown lines is **highlighted in gold** with a small
   count chip, so overlap between lines — the same handful of people carrying
   several lines — is obvious at a glance.
5. **Compare** — once you have 1+ named lines, pick which ones to compare
   (and which games to include) for a stats table (points played, **avg
   point leverage** — the mean Leverage across a line's points, showing
   which lines get deployed in the tightest, highest-stakes moments vs.
   mostly decided games — hold/break rate, throw/huck/assist completion,
   blocks, opponent turnovers, red-zone conversion), per-line
   **Scoring Efficiency** gauges, and per-line **field diagrams** with the
   same category filter used elsewhere. Once defensive possessions are
   tagged, **Defence by scheme** shows each line's stop rate in each scheme.

   The last two rows are small **histograms of possession length** — how many
   throws a possession took, split by how it ended: one for possessions that
   scored, one for possessions that turned it over. Bars are that line's
   *share* of possessions in each bucket (1–9 throws, then 10+), so lines that
   played more points don't just look bigger, and the y-scale is shared across
   the row so columns read against each other directly. Hover a bar for the
   raw count; the caption gives the median and sample size. A possession that
   neither scored nor turned — the point ended around it — is in neither
   histogram.

   In the **published team report** the point-picking panel moves below the
   comparison, since teammates come here to read lines rather than curate them.

A **"Clear all line data"** button (with a confirmation prompt first) wipes
every saved line if you want to start over.

Your named lines are saved with the rest of the season's data, plus an
**Export/Import lines.json** button for copying your curation into another
team or sharing the file with a teammate.

## Thrower-Receiver Analysis  ·  *Team Report*

Looks at specific thrower → receiver connections rather than individual
players or lines:

- A **heatmap** (throwers × receivers, axis-labeled so rows/columns are
  never ambiguous) gives an at-a-glance view of the whole passing network —
  click any cell to add that exact pair to the **Compare Pairs** section
  below (up to 7 at once) and jump straight to it. A **"Color by" toggle**
  switches what each cell shows:
  **Number of Passes**, **Total Yards**, **Avg Yards / Throw**, **Forward
  Yards**, or **Avg Forward Yards / Throw**. Only Number of Passes splits
  each cell into two segments (color = completed count, red = incomplete
  count, sized proportionally) — the other four are yardage stats with no
  incomplete-pass analog, so their cells are a single solid color. Colors
  come from a multi-hue scale (navy → teal → gold) rather than shades of
  one color, so nearby values stay visually distinct, and every cell has a
  hairline border so boxes never blur together even at the low end of the
  scale. A gradient legend below the grid spells out what the colors mean.
  A second **"Totals" / "Per thrower" toggle** rescales every metric
  against each thrower's own numbers: Number of Passes, Total Yards, and
  Forward Yards switch from a raw count to that receiver's *share of the
  thrower's total* (e.g. "18% of Sean's throws went to Emily"); Avg Yards /
  Throw and Avg Forward Yards / Throw switch to a *ratio against the
  thrower's own average* (e.g. "1.3x Sean's average yards per throw" for
  their favorite deep look). The legend and cell tooltips update to match
  — percentages for share metrics, "x" ratios for rate metrics — and the
  color scale's floor is the smallest value actually observed rather than
  a fixed zero when there's no natural zero to anchor to (a ratio-to-average)
- **Compare Pairs** — pick up to 7 pairs, either from the selector or by
  clicking cells in the heatmap above (a caption under the heatmap spells
  this out), with a **"Deselect all"** button next to the selector to clear
  the picks in one click. Shows a compact stats table with one row per
  selected pair, followed by a **field-diagram comparison** — same category
  filter (Assist attempts / Huck attempts / Throwing errors / Receiving
  errors) as Player Analysis's Impact Map, plus a direction rose diagram per
  pair showing that connection's overall throw-direction tendency
- **All pairs data** — the full **sortable, filterable table**, one row per
  pair that's actually thrown to (throws, completions/%, assist attempts/%,
  huck attempts/completions/%, total and per-pass forward yards, total and
  per-pass pass distance), at the bottom of the page. Every column filters
  live: text columns by substring, numeric columns by a "≥" minimum — handy
  for e.g. "N ≥ 10" to cut out noise. CSV download reflects whatever's
  currently filtered

A shared **Games filter** scopes the heatmap, Compare Pairs, and the All
pairs data table together. Once passes are tagged, Compare Pairs adds a
**From the film** table: each pair's completion by hand, release, distance
and throw group.

## Field Analysis  ·  *Team Report*

One large, screen-responsive field diagram with independently combinable
filters:

- Separate **Thrower** and **Receiver** dropdowns (1 to all players each)
  — a pass only shows if it matches both, so you can look at everything
  thrown *by* someone, everything thrown *to* someone, or a specific
  thrower→receiver connection
- **Games** filter
- **Combined / O-points / D-points**, matching the same convention used
  everywhere else in the report (based on which side the *point* started
  on)
- **Full Field / Red Zone** — Red Zone shows entire possessions that had
  at least one throw originating within 20 yd of the goal line, including
  the throws from before the disc got there; a long throw that merely
  *lands* in the endzone from farther out doesn't by itself qualify
- **Final Throw / Entire Possession** — for goals and turnovers
  specifically, choose between showing just the deciding throw or the
  whole possession that led to it
- **Export as PNG**, which bakes in a small header summarizing exactly
  which filters were active

- **Color by** also offers the tagged **hand**, **release** and **distance**
  (untagged passes in grey)
- A **pull map** — where our tagged pulls landed, with the out-of-bounds
  rate and where out-of-bounds pulls were tapped in

## Defense  ·  *Team Report*

The defensive video tagging in one place, with a **games filter**. Click any
column heading to sort a table by it; click again to reverse the order.

- **Schemes** — each opponent possession tagged with the defence we played:
  how many we stopped (it ended in a turnover), how many they scored on, and
  the stop rate. A last row covers possessions after they called a timeout.
- **How they gave it back** — the opponents' turnovers, forced (our blocks)
  vs. unforced, as pies by block type and by tagged turnover reason
- **Blocks by player** — each player's blocks by tagged block type
- **Pullers** — tagged pulls by who pulled: in and out of bounds, and how
  often we broke (scored) on those points

## My clips  ·  *Team Report*

Pick a player to get every tagged moment they're in — throws, catches, blocks
and pulls — grouped by game, each opening that game's video at that moment.
Filter by **role** (Throws / Catches / Blocks / Pulls) and by **games**. Only
tagged events with a video timestamp are listed.

## Player Report Generator  ·  *admin only*

One player's season for captains and coaches to review, set against the team
and against players of the same gender. Players never see it. Pick the player
and the **games**; **Print** prints the report. Click any table heading to
sort by it; click again to reverse the order. Under the headings, every column
can be filtered: a **min / max** for a number column, a checklist of values
(**All** / **None**) for a column with a few values, and a text search for the
rest. Filters on several columns apply together; the table says how many rows
match, and **Clear filters** shows them all again. A totals row hides while a
filter is on.

- **Peer group** — at the top: which of twelve groups the player is compared
  with — O-line or D-line, handler or cutter, MMP or WMP — and why.
  - **Line:** the side they started more points on.
  - **Handler or cutter:** within their gender, players are ranked by how
    often they pick up the disc to start a possession (handlers do it more)
    and how many yards their catches gain (cutters gain more); the top 40% are
    handlers. Players with too few touches to tell are put down as cutters.
  - **Gender:** from the Statto export.

  Each guess uses the whole season (every game), whatever games are chosen.
  Change any of the three with the **Line**, **Role** and **Gender** menus
  (**Auto** goes back to the guess). Your choice saves with the season, is
  kept by Season setup's saves and its custom-data export, and is never in
  the published Team Report. The other players in the group are listed; click
  one to open their report.
- **Season Totals** — with three more columns: **Peer average** (the other
  players in their peer group, over the same games), **Team percentile** and
  **Peer percentile** (the share of the other players, or of their peers, that
  they're ahead of, ties counting half; for errors, fewer is better).
- **Player Analysis** — the same tables as the Team Report's Player Analysis
  tab, for this player: season totals, efficiency, directions, connections and
  what the film says about their throwing.
- **Defense**
  - **Blocks** — their blocks by tagged block type, and their blocks per
    defensive possession beside the team's and their gender's (pooled: every
    player's blocks over every player's defensive possessions), with their rank
    among players with 10 or more defensive possessions.
  - **Defensive possessions** — every opponent possession they were on the
    field for, with the scheme we played and how it ended. Possessions that
    ended with their block are highlighted. Each row opens the video at that
    possession.
- **Offense**
  - **Offensive possessions** — every possession of ours they were on the
    field for: their touches, their share of the team's touches, and the
    forward yards they caught and threw (completed passes only), plus how the
    possession ended. A touch is every throw, plus the goal catch. Possessions
    that ended in their throwing or receiving error are highlighted, with the
    error in the **Their error** column. Each row opens the video at the
    possession's first tagged throw.
  - **Thrower / receiver map** — their throws (or the throws to them, with
    **Receiver**), filtered like Player Analysis's impact map. Click an arrow to
    play that throw in the docked player beside the map.
  - **Throws breakdown** — for each tag (throw, release, distance, stall), how
    much of their tagged throwing each kind is (bar) against the team's mix
    (tick), and their completion rate for it against the team's (tick, with
    the difference in points). Counts tagged throws only. Switch to
    **Receiver** for the **Receiver breakdown**: the same for the throws made
    to them — what kinds of throws they get against the team's mix of all
    throws, and how often each kind is completed to them against the team's
    rate — plus the tagged catch (uncontested, contested, layout).
  - **Their turnovers** — every throw of theirs that was turned over (except
    ones scored as the receiver's error alone) and every drop, with its kind,
    the other player (the receiver of their throw, or the thrower of a pass
    they dropped) and whether that player is WMP or MMP, every tag from the
    video (throw, release, distance, stall, catch, turnover reason, out of
    timeout, notes) and the yards the throw was going for.
  - **Turnovers that weren't their fault** — their throws scored as a receiver
    error, and throws to them scored as a thrower error, with the tagged reason.
- **Puller** (only if they have a tagged pull in these games)
  - how many of the defensive points they played with their gender in the
    majority (4 MMP for a man, 4 WMP for a woman) they pulled on;
  - their average pull depth (from our goal line to where an in-bounds pull
    landed) and in-bounds rate, beside every same-gender pull's;
  - a map of their pulls in green (out-of-bounds ones where they were tapped
    in) over everyone else's same-gender pulls in grey. Click a green spot to
    play that pull.

## Gender Analysis  ·  *Team Report*

For mixed rosters, using Statto's own player gender field (no external
spreadsheet needed): infers each point's on-field gender ratio (4
women-matching players / 3 men-matching, or 3/4) directly from who was on
the field, then compares every thrower's actual rate of throwing to WMPs
against the rate you'd expect from someone who paid no attention to
gender at all.

- Default view: **deviation from gender-blind fairness** — one boxplot for
  WMP throwers, one for MMP throwers, each player shown as a jittered dot
  in percentage points above/below their own personal fair-share baseline,
  with hover tooltips and a 0pp reference line
- Toggle to **raw % by ratio** to see the original two-panel view (percent
  of throws to WMPs under each gender ratio, with the fair-share line drawn
  in for each group)
- A **games filter** and a **minimum-throws filter** (5+/10+/20+/All),
  since a player with only a couple of relevant throws can swing wildly by
  chance alone
- A full written explanation with a worked example sits above the chart —
  worth reading once if the "percentage points above/below fairness" idea
  is new to you

## Time Series  ·  *Team Report*

Tracks one stat game-by-game across the season as a line chart, so you can see
form and trends rather than just season totals.

- A **By Player / By Line** toggle at the top switches what the lines represent.
  In player mode you pick players and can add whole-team **average** and
  **total** reference lines; in line mode you pick curated lines (from Line set
  up) plus **All Lines** — the whole team.
- A **big stat dropdown** covers box-score counts and rates, the **EDGE**
  metrics (the ones that read game-by-game), and — in line mode — line stats
  like hold/break rate, scoring efficiency, and completion %.
- The **x-axis** is every game in order, with **dashed lines separating
  tournaments** and each **opponent's name tilted underneath, coloured green for
  a win and red for a loss**. Hover (or tap) any game for a tooltip with the
  exact values, and for rate stats the underlying fraction (e.g. `38/45 · 84%`).
- **Export / Copy** the chart as a captioned PNG, or **Copy view link** — a URL
  that reopens the exact chart you're looking at (it stores the chart's
  settings, not the data, so it opens against the current Team Report).

## Advanced Stats — Ultiworld EDGE Stats  ·  *Team Report*

One row per player, filterable by game/tournament, with the **EDGE** family of
goal-equivalent and efficiency metrics:
**EDGE-O / EDGE-B / EDGE** (production — offensive, block, and total goal
equivalents), **xEO / xEB / xE** (the same per unit of expected opportunity),
**CP+** (a retention-rate twist on completion %), **PE-O / PE-B / PE**
(per-possession efficiency, empirical-Bayes smoothed), and **CR** (a 0–100
composite rank). Each stat has a plain-language description on the page, which
also links out to the [Ultiworld EDGE reference page](https://docs.google.com/document/d/1ZgBKIX0DtGNomjwr1EuvsOkK4QRB6GP4/edit)
for the full definitions and worked examples.

Two things to know, since this report only has *your* team's season and no
league data: the framework's league-relative ratings (**PER-O**, **PER**) are
omitted, and the game-condition adjustments use your own season's scoring
efficiency as the reference — so the numbers are comparable across your roster
but not against outside benchmarks. (Opponent turnovers, needed for the game
scoring-efficiency term, are inferred from the per-point defensive-possession
count.)

## Raw Data  ·  *Team Report*

Export the underlying data behind the report, scoped to a shared **games
filter** (1 to all games):

- **CSV exports** (six, each with a live row-count preview before you
  download): **Passes** (one row per pass, with derived yardage/huck/
  assist-attempt columns, plus that pass's point's **leverage**, so you
  don't have to re-derive field geometry yourself), **Points** (one row per
  point — including points the opponent held with zero of our recorded
  passes, since Statto only tracks this team's actions, making this the
  only reliable source for point-by-point score progression — also carries
  **leverage**), **Blocks**, **Players (per game)** (every selected
  game's box score combined into one file — the one bulk export that isn't
  already available a game at a time), **Season Leaderboard**, and
  **Game Summaries** (one row per game, with the nested line-stats/
  scoring-efficiency data flattened into columns)
- **Machine-readable export** — two paired files, each with its own
  **Download** and **Copy to Clipboard** buttons, meant to be handed to an
  LLM together:
  - **Data (JSON)** — the raw per-game data (points/passes/blocks/lineups,
    box scores, summaries) plus a season leaderboard for the selection. It
    carries its own glossary, a short orientation section (coordinate
    system, what turnover/assist/isOffense mean), a **style guide** (the
    report's actual colors, fonts, and field-diagram drawing conventions,
    copied from its own CSS/SVG code), and a **formulas** section (exact
    definitions for the trickier derived stats, plus a gotcha about
    combining rate stats across games) — all self-contained, so it's still
    usable if it ever gets separated from the file below. It also carries
    the two video-tagged event lists that exist nowhere in the Statto data
    itself — **pullEvents** (who pulled, where it landed) and
    **opponentTurnoverEvents** (opponent turnovers that weren't our blocks)
    — for whatever games have been tagged. A **roster[]** array names every
    player with `hasPhoto` / `photoFile`, pairing up with the photo ZIP below.
  - **Player photos (ZIP)** — one PNG per player who has one, named
    `photos/first_last.png` to match `roster[].photoFile`. Photos are
    deliberately *not* base64'd into the JSON: 256px PNGs would add megabytes
    to a file meant to be pasted into a chat, and an LLM can't view an image
    out of a JSON string field anyway. Hand over the ZIP alongside the JSON
    when you want faces (player cards, an awards graphic, a scouting
    one-pager); skip it and nothing else changes.
  - **Context (Markdown)** — the fuller companion: the same glossary,
    orientation, style guide, and formulas in prose/table form, a
    ready-to-use prompt template for generating a game summary (narrative,
    individual outliers relative to season norms, and the supporting stats
    — not just a stat dump), and a set of example questions — descriptive,
    actionable (practice focus areas, lineup changes, turnover-risk
    connections), and visual (asking the LLM to draw a custom chart or
    field diagram in the report's own style)

  This export deliberately doesn't include every derived table the report
  itself shows (a thrower-receiver pair matrix, for instance) — those are a
  simple aggregation over the raw passes below, and the useful slice
  depends entirely on the question. Rather than lock an LLM into the
  report's own predefined views, the formulas section gives it the exact
  math to compute whatever slice a question actually needs, consistent
  with what the report itself would show.

## Stat glossary

A few terms that come up throughout the report and aren't self-explanatory:

| Term | Meaning |
|---|---|
| **Clean hold** | An offensive-starting point that was won with no turnover along the way |
| **Dirty hold** | An offensive-starting point that was won, but only after at least one turnover and recovery |
| **Break** | A defensive-starting point that was won |
| **Opp hold** | A defensive-starting point that was lost (the opponent just held their own point) |
| **Broken** | An offensive-starting point that was lost |
| **Huck (attempt/completion)** | A throw that gains 27+ yards downfield, regardless of who threw it |
| **Assist attempt** | A throw whose target location is inside the attacking endzone, whether or not it was actually caught |
| **Huck/assist reception** | The receiver-side mirror of the above: how often *this player*, when targeted deep or in the endzone, actually came down with it |
| **Red zone** | Within 20 yd of the attacking endzone; a red-zone "entry" requires a throw that *originated* there, not one that merely lands there from farther out |
| **Offensive utilization** | Of the points a player was on the field for that either started on offense or where their line got a block, the percentage where they recorded at least one touch |
| **Scoring efficiency (Per Point / Per Possession / First Possession)** | Three ways of measuring conversion rate — by point, by individual possession (a point with a turnover-and-recovery has more than one), or restricted to clean, first-try conversions only |
| **Plus/minus** | Goals + assists + blocks − turnovers |
| **Leverage** | How much a single point's outcome could swing the game's eventual result, 0–10 (10 = a double-game-point, where either team scoring next ends the game outright; near 0 = an already-decided blowout). Modeled as a fair (50/50) race to that game's actual final winning score, with a square-root reshape so mid-to-late-game situations don't read as more compressed than they feel — see [Games](#games-one-page-per-game-reached-via-the-games-dropdown----team-report) |
| **High-leverage points played** | How many of a player's points had Leverage ≥ 7 — points close to a coin flip on the game's outcome, typically late and close — as opposed to raw points played, which counts every point regardless of how much it mattered |

## Notes on data quality

- A very small number of passes or blocks in a Statto export can have a
  blank/unresolvable player reference (Statto allows this for plays
  attributed to "Unknown"). These are excluded from anything scoped to a
  specific player, since there's no real identity to attribute them to —
  this can occasionally make a total look a few events lower than you
  might expect from a quick manual count.
- Field-position stats (yardage, huck/red-zone thresholds, the field
  diagram itself) assume standard USAU dimensions: a 70×40 yd playing
  field with 20 yd endzones at each end.

