# Tempest — Engineering a native translation

**Atari, 1981 · Technical deep dive**

> One geometry engine, sixteen wells, five enemy families and a collection of carefully tuned byte tables. The apparent complexity of Tempest is largely the interaction of small reusable algorithms, not ninety-nine independently programmed levels.

![Sixteen original wells projected by the native Python engine](docs/images/01_well_atlas.png)

*Figure 1. All sixteen well designs in game order. Generated from the native geometry tables at a common beam scale.*

[Run Help](README.md) · [Verification and known limits](#verification-and-known-limits) · [Source map](#source-map)

## 1. Translating a program rather than its processor

The starting reference contained Atari's original MAC65 source, an assembled ROM set, a 6502 implementation, a static instruction translation, and a model of the Analog Vector Generator (AVG), Math Box and sound hardware. That was excellent material for investigation, but not an appropriate runtime for a native port. The generated instruction blocks still manipulated CPU registers, a memory map, flags, stack addresses and timing. Rewriting those blocks in another language would not change their architectural dependency on the original machine.

The native implementation instead translates the meaning of the routines. A `Game` holds player position, lives, level, shots and camera state. `FirstWave` (the historical class name now covering all levels) holds nymphs, enemy objects, spikes, pulse state and difficulty parameters. `Well` projects named geometry; `ArcadeSession` owns the game executive; `Sequencer` updates audio register envelopes independently. The program directly emits beam segments rather than constructing executable display lists for an emulated AVG.

```mermaid
flowchart TD
    Input[Host spinner and buttons] --> IRQ[Input samples and sound envelope clock]
    IRQ --> Game[Native Game and ArcadeSession]
    Tables[Well, contour, movement and artwork data] --> Game
    Game --> Combat[Enemy objects and collisions]
    Game --> Geometry[Fixed-point projection and vector pictures]
    Combat --> Geometry
    Game --> HUD[Vector text, scores and attract pictures]
    Geometry --> Display[Beam segments to pygame-ce]
    HUD --> Display
    IRQ --> Sound[Dual POKEY sound-relevant synthesis]
    Sound --> PCM[PCM audio output]
```

The golden rule for this project is **source first, reference second**. When a visual discrepancy is spotted in MAME, investigate the original routine, verify its arithmetic and control flow, then fix the translation. Do not tune an approximation just to match a screenshot. The original compiled program is particularly useful as an isolated subroutine oracle. It lets us distinguish an incorrect native calculation from an artifact of final screen rasterization.

## 2. The clock domains

The native clock constants in `game.py` are derived from the original board timing. The engine steps input and sound four times per nominal display frame, and executes gameplay once every nine interrupt intervals. The host renderer can update independently from the gameplay tick.

| Domain | Calculation | Nominal rate |
| --- | --- | ---: |
| Original CPU / POKEY input clock | 1,512,000 Hz | 1.512 MHz |
| Native interrupt abstraction | 1,512,000 / 6,144 | 246.09375 Hz |
| Native display frames | IRQ / 4 | 61.5234375 Hz |
| Native gameplay updates | IRQ / 9 | 27.34375 Hz |
| One logic update | 9 × 6,144 / 1,512,000 | 36.57 ms |
| Host audio output | PCM sample clock | 44,100 Hz |

These rates are nominal. The original CPU can spend additional time executing routines or waiting on vector hardware. The native scheduler is not a cycle-by-cycle replacement of those variable execution delays. This distinction matters especially during dense displays, transitions and attract timing.

### Spinner input

The original player position is an eight-bit circular coordinate: sixteen counts per lane, with the high nibble selecting a lane and intermediate bits selecting the claw pose. In native `Game.input_sample`, a four-bit spinner counter wraps modulo 16; the signed difference is reconstructed and accumulated. Pending host input is sampled in steps limited to ±7 counts. `move_player` clamps the accumulated delta to ±31, then subtracts it from the position. The position wraps modulo 256 on closed wells and is clamped to 0…239 on open ones. A host multiplier lets a modern USB rotary controller feel comfortable without changing the source-level movement restrictions.

## 3. Geometry: a three-dimensional game without a general 3D engine

Each well has sixteen two-dimensional vertices in a cross-section, stored as integer X/Z bytes. The lane order, open/closed flag, local angles, eye depth, vertical camera position and screen-center offset are named tables in `tables.py`. The cross-section is reused at different depths along the tube. The native renderer needs no mesh, triangle rasterization, texture or Z buffer.

For the ordinary positive-depth projection in `WORSCR`, the native `project` function computes each axis independently:

```text
d       = max(1, depth - eye_y)
delta   = world_coordinate - eye_coordinate
q       = floor(128 × abs(delta) / d)
output  = saturate_16bit(center_offset + sign(delta) × q)
```

The final AVG base scale used by `beam` is 255/512, with vertical sign inversion. The rim lies at `$10`, the far end at `$F0`. For level 1, the eye is at −24 depth units, so the divisor is 40 at the near rim and 264 at the far end. The same cross-section occupies about 15% of its near-rim size at the far end, before integer rounding and screen centering. It is that division, rather than an artistic scaling guess, that gives Tempest its depth.

![Projection and actual figure-eight vertex order](docs/images/02_projection_and_winding.png)

*Figure 2. Left: one lane's projected edge at four original depth values. Right: the figure-eight geometry in actual vertex order. The arrows follow increasing indices; the two loops have opposite winding.*

### The Math Box and `CASCAL`

Atari offloaded expensive signed multiply/divide operations to dedicated hardware. The supplied `MBUDOC.DOC` describes the Math Box; `ALDIS2.MAC` uses it to transform world coordinates and obtain the scale for absolute vector pictures. `CASCAL` is not equivalent to taking a floating-point sprite size and drawing it: it produces the AVG's binary/linear scale fields. The native function computes a low-16-bit fractional quotient using integer division, adjusts the high byte, and shifts the pair until the leading carry determines the binary scale. The linear scale is then formed from the normalized byte. The equivalent beam-scale factor is `(255 − linear) / (256 × 2^binary)` for the relevant picture operations.

This is why the replacement is a handful of Python arithmetic statements rather than a Math Box register protocol. The source-reference division check covered 57,600 projected vertex/depth combinations (115,200 individual axis divisions). The charge artwork scaling was checked separately at 3,600 well/depth combinations. Normal projection and those sampled scales match the reference; some other pictures and moving-camera clipping still use continuous-equivalent calculations, explicitly noted below.

### Why level 16 reverses the apparent controls

The figure-eight well is not a special spinner mode. Its sixteen vertices form a continuous ordered path whose two lobes wind in opposite directions. The same `MOVCUR` increment/decrement rule therefore appears clockwise on one half and anticlockwise on the other. The crossover changes the apparent rotational sense without any special reversal code. The geometry recurs on levels 32, 48, 64, 80 and 96. The developer's reported isolated check exercised all 256 positions with 70 spinner inputs on level 16. The player also confirmed the behaviour visually. The earlier general `MOVCUR` comparison is available in `tools/compare_pulsar.py`.

### The claw does not have to fit perfectly

`DSPCUR` uses a set of eight relative vector poses, transformed in a local lane basis. If the edge between two projected vertices is `(dx, dz)`, a relative `(u,v)` vector becomes `(u·dx − v·dz, u·dz + v·dx)/8` in the native implementation. The edge differences are bounded as in the translation. The claw is thus built from reusable poses rather than individually tailored polygons for each well. At certain bends a claw outline appears to overlap a spoke or fit slightly awkwardly. That was visible in both native play and MAME during development; we deliberately did not redesign the artwork. The geometry governs motion and collision, not whether the drawn claw contour is perfectly fitted to the rim.

## 4. The real size of the game: difficulty as data

![Size of the native Python source by module category](docs/images/10_source_size.png)

*Figure 3. Source byte counts from the packaged `tempest/` Python files. Named table modules include the pre-extracted multilingual, skill and attract vector data. Compressed size is much smaller; the chart is not the original ROM size.*

The runtime contains only a relatively small amount of executable game logic. The largest modules by uncompressed bytes are `language_tables.py`, `skill_tables.py` and `attract_tables.py`: they hold extracted vector presentation data. Their bytes should not be mistaken for hand-written gameplay logic, CPU emulation or the size of the original arcade program. This is a pragmatic trade-off: decode the original artwork offline, then render named vector segments directly at runtime.

Atari's `CONTOUR` routine selects many values together: signed fixed-point enemy velocity, charge velocity, fire interval, enemy shot limit, population, per-type minima/maxima, carrier contents, initial spike depth, pulse range and step, Fuseball frequency, rim flipping behaviour. Native early-wave data lives in `combat.py`; the later records are represented by `contours.py`. The constructor uses those parameters rather than dispatching into a unique per-level implementation.

![The actual native medium-difficulty contour progression](docs/images/03_difficulty.png)

*Figure 4. Data measured directly from `FirstWave` for levels 1–98. The alternating late-wave velocity and stepped firing delay are visible; these curves are not smoothed.*

| Level range | Palette group | Principal changes |
| --- | --- | --- |
| 1–16 | Blue | Flippers, then Tankers (3), Spikers (4), Fuseballs (11) |
| 17–32 | Red | Pulsars and electrically marked lanes |
| 33–48 | Yellow | New Tanker contents, faster rim flips |
| 49–64 | Cyan | Faster pulse progression; Pulsars can fire from 60 on Medium |
| 65–80 | Invisible | Larger electrical range; invisible well colour |
| 81–98 | Green | Later difficulty and population tables |
| 99 | Green | Independent well selection (1–16) and contour selection (65–96); level number stays 99 |

The invisible wells are not missing geometry: the palette maps the well to an unlit colour while the geometry and collisions continue to exist. On level 99, the display level, actual geometry and contour level are distinct properties. This is why random selection does not require new code for a hundredth level.

### The significance of byte arithmetic

DIP difficulty changes are not generic floating-point multipliers. Easy and Hard modify the signed raw velocity byte with shifts, one's complement or sign extension, and carry from the last shift. The original `CONTOUR` subsequently uses `TIMES8` to produce the signed 8.8 velocity. Medium1 and Medium2 select the same branch. Easy reduces the shot cap and early rim speed; Hard raises shot caps, the nymph count and enables Pulsar charges earlier. Spiker and charge velocities are independently derived and are not multiplied by this particular DIP adjustment.

One source audit caught an easily missed MAC65 convention: bare `35,39` in `WSPIMX` are hexadecimal, whereas `35.,39.` in `WSPIMI` are decimal. The assembled routine confirmed the apparent mismatch in some minima/maxima. We retained the resulting values rather than silently normalizing them. The later contour check covered 1,764 parameter values; the four-setting DIP comparison covered 4,680 values, including all 32 possible level-99 contours in each setting.

## 5. Enemies: five reusable behaviours

![Actual vector artwork of the player and enemies](docs/images/04_vector_catalog.png)

*Figure 5. Native vector pictures individually enlarged for inspection. The displayed sizes are not a scale comparison. Enemy art is rendered from the same routines as the game.*

The initial red dots beyond the far rim are the source's **nymphs**, a queued population rather than fully active enemies. Their motion and allocation select an available enemy slot. Tankers can reserve space for their contents; the exact original allocation ordering is complex and remains an area where the native scheduler is not cycle matched.

| Family | Original idea | Native translation |
| --- | --- | --- |
| Flipper | Climb and pivot around a spoke, then pursue at the rim | Signed 8.8 depth, lane, direction, angle, goal, wait and CAM-like progression |
| Tanker | Carry two enemies, then split into adjacent lanes | Carrier content selects Flippers, Fuseballs or Pulsars; boundary rules handle open wells |
| Spiker | Travel outward, leave a persistent obstacle, return | Per-lane spike tip, turnaround and possible Tanker conversion |
| Fuseball | Travel along vertices, cross between spokes | Crossing interpolation and collision window; special points display |
| Pulsar | Electrify a lane in addition to travelling/flipping | Shared signed pulse phase, lane occupancy, range and timed attack |

Original movement tables and the `CAM` routines allow different wave strategies to be assembled from elementary motions: climb straight, jump after a set number of updates, spiral, alternate direction or avoid the claw. `COWJM2` uses the presence of a spike to choose whether to jump; `AVOIDR` changes direction relative to the player. The native class structure is readable but its detailed `CAM EXIT` timing is an approximation where noted in the code.

### Collisions are topological, not pixel based

A shot occupies a lane and a depth. An invader may be on a single lane or crossing its boundary. The collision routine checks lane occupancy, depth range and the enemy's state. In particular, a stationary Flipper at the rim is not the same as a Flipper halfway through a pivot. Early native code incorrectly excluded all rim enemies. Source examination revealed that `FIREPC` calls `COLCHK` immediately on creating a player shot, so there is a real firing opportunity during a flip before capture. Both the immediate check and the mid-flip adjacent-lane test were restored. No enlarged collision rectangle was invented.

Spikes are a persistent sixteen-element depth array. Shots shave a spike down, awarding one point per successful hit, and the projectile slows after its first contact. A Spiker destroyed before it finishes still leaves the accumulated spike. After a wave is cleared, descent checks the claw against the tip in its current lane; reaching the tip is a collision unless it has been shortened sufficiently. The Superzapper destroys enemies, not the spikes themselves. Its two uses per wave are independent of life loss. The first use scans enemy slots repeatedly; the second has a shorter sequence, intended to remove one enemy. Tankers destroyed by the zap do not release their contents.

### Pulsar warnings: the rim is not a wall

During the introduction of the red levels, missing rim sections looked like a graphics bug. `DSPWEL` instead marks Pulsar occupancy in spoke status flags. Its outer-edge picture deliberately turns off the occupied rim. `MOVCUR` does not consult the visibility flag. A dormant Pulsar lane can be crossed; an active Pulsar in range kills a claw in its lane. A mid-flip Pulsar does not deliver the same straight-lane attack. The default potency boundary is `$A0`, and the later contour uses `$C0` from level 65.

The flags also determine the illumination of neighbouring spokes. The source comparison caught a palette-index error: red-wave dormant Pulsars are yellow and the active spokes alternate white and green, not a hard-coded cyan colour. The original routine's slot values are mapped through `COLTAB`; the same slot can mean another colour on another group. A targeted source check covered 34,720 movement, 1,680 spoke flags and 648 straight-motion electrical collision cases. Native movement and the warning logic were checked separately, precisely because drawing and collision are different systems.

## 6. A remarkable economy of vector artwork

### The player explosion: subroutine fall-through

![Single outline, nested outlines and the actual nine-stage animation](docs/images/05_player_explosion.png)

*Figure 6. Actual SPLAT artwork and native palette states. The top comparison shows what is lost if each entry is treated as an independent picture. The lower strip shows the nine selected stages, each sampled on its first update.*

The original bullet-death animation initially looked too sparse and ended in an anomalous shrapnel shape. The user supplied a short MAME capture, but instead of matching its apparent poses manually, we traced the actual `CHPLKI`, `PROEXP` and vector subroutines. Atari's `ALVROM.MAC` uses a particularly clever structure: `SPLAT1` sets the largest scale and calls the common `SPLAT` shape, then execution falls through to `SPLAT2`. It calls the same shape at another scale, continuing down to `SPLAT6`, which falls directly into the common artwork. The selected entry address therefore determines **how many outlines are drawn**. It is a compact vector-language form of nested calls without duplicated geometry.

```text
Entry SPLAT1 → draw at scale 0,$00
             → SPLAT2 → draw at scale 0,$40
             → SPLAT3 → draw at scale 1,$00
             → SPLAT4 → draw at scale 1,$40
             → SPLAT5 → draw at scale 2,$00
             → SPLAT6 → draw at scale 2,$40 → return
```

The original shared shape draws 24 line segments. At maximum size, all six outlines are present: 144 segments, each using the selected colour slots. `TSPTIM` chooses the starting entry and its duration; the native stage table is:

| Stage | Entry | Visible updates |
| ---: | --- | ---: |
| 0 | SPLAT6 | 2 |
| 1 | SPLAT5 | 2 |
| 2 | SPLAT4 | 2 |
| 3 | SPLAT3 | 2 |
| 4 | SPLAT2 | 2 |
| 5 | SPLAT1 | 4 |
| 6 | SPLAT3 | 3 |
| 7 | SPLAT5 | 2 |
| 8 | SPLAT6 | 1 |

The independent `TEXPDN`/`TEXINC` counter for a bullet death expires at `$15`; `PROEXP` advances before display. Only counts 1 through `$14` are visible. The previous translation incorrectly drew the following shrapnel picture even though the lifetime had already expired. On the final stage, `SETSHR` calls `INICOL` and restores all three explosion palette slots to white. The actual sequence thus ends with one small white outline and then nothing. It does not need an artificial fade or an extra particle effect.

The corrected isolated reference comparison reported 672 relative vector segments across the nine stages, with matching coordinates, colour and intensity. The twenty updates occupy roughly 731 ms at the native nominal logic cadence. The other death causes retain their different pictures: Flipper capture with sparks, Fuseball dots, and Pulsar/spike shrapnel. Their exact timing and retreat lifecycle have not been audited to the same depth as bullet death.

### The enemy explosion: four pictures, not a placeholder

![Original EXPL1–4 enemy burst sequence](docs/images/06_enemy_explosion.png)

*Figure 7. Actual native near-rim explosion pictures drawn at a common scale. The asymmetric second pose is intentional.*

Atari's `SPOK16` macro generates eight intersecting diameter strokes. The four `EXPL` entries increase nominal size by powers of two. `CASCAL` selects their overall depth-dependent scale: a distant enemy explosion is small, a rim explosion can be large. The assembled short-vector instructions in `EXPL2` produce slightly asymmetric endpoints. We kept them rather than replacing them with a mathematically perfect starburst. `GENEXP` allocates eight slots, reusing the oldest if necessary; `PROEXP` advances the age by three and expires ordinary bursts at `$10`. Fuseball score pictures use a separate lifetime and vector artwork. The `ANALYZ` logic waits for outstanding explosions before beginning the descent. All 5,950 sampled relative enemy-explosion and score-picture segments matched the original reference in the development comparison.

### Incoming enemy charges

`ESHOT1–4` contain four disconnected white strokes and four red dots, rotated through four pictures. The initial Python combat preview had a tiny white diamond placeholder; its incorrect size made the game unnecessarily difficult to play. Decoding the original charge pictures and applying `CASCAL` corrected the visible projectile without changing velocity or collision geometry. The documented reference check compared 448 pose/scale cases. The change is a particularly useful illustration of why the original pictures and depth arithmetic both matter.

## 7. The journey between levels

Clearing the last enemy does not morph the well into another geometric shape. Atari moves the claw and the camera down the existing tube. The native camera position follows the depth with accelerating fixed-point movement. Once the claw reaches `$50`, the starfield begins: eight depth planes cycle through four original dot patterns, moving towards the viewer. The old well recedes or clips out. The next well starts at eye depth `-$600` and approaches by `$18` units per update; its center is adjusted using a signed fixed-point increment.

The distinction between this movement and the `WORSCR` projection is important: the world coordinates do not have to change to convey travel through the tube. A safe arrival awards any deferred starting bonus, advances the displayed level, selects new parameters and restores the wave's Superzapper. Spike collision during descent is a genuine gameplay test, not just an animation cue. The native star size/brightness and off-screen clipping are continuous-equivalent or bounded approximations in some cases; exact whole-screen transition parity is not claimed.

## 8. Original attract, typography and cabinet executive

![Rainbow boxes and logo generated by the native executive](docs/images/07_attract_logo.png)

*Figure 8. Four actual updates of the BOXPRO/LOGPRO sequence. No prerecorded logo animation or modern font is used.*

Tempest's demo is not merely a recorded input sequence. `AUTOCU` scans enemy slots, selecting the closest eligible threat by depth, with the original tie-order and signed lane difference. `FIREPC` decides whether to shoot using the absolute lane difference of nearby enemies and charges. `PRORAT` selects one of the first eight levels. The demonstration is silent; `SNDON` suppresses normal effects in attract mode. Our demo object is separate from the paid game, so it cannot consume credits or write scores.

For the rainbow logo, `BOXPRO` and `LOGPRO` manipulate two counters, the near and far ends of the outline sequence. The display routine iterates through the depth range and changes palette slots according to depth. A small set of original box/letter pictures creates the approaching logo. In Python, the original fixed-point picture data is extracted offline; the animation counters and selection are live. The 223 original logo display updates were compared with the reference, covering 91,088 vector segments. The autonomous steering comparison covered 4,096 cases.

![Skill selection and high score screens rendered using the original vector lettering](docs/images/08_arcade_screens.png)

*Figure 9. Native skill selection and default high-score ladder, with original vector artwork and text.*

`SCORES` and `UPSCLI` lay out the active and inactive scores. A six-character, zero-suppressed score is assembled from vector glyphs. A small claw icon represents a spare life; the controlled claw is excluded from the active player's reserve count. The game does not display an invented numeric Superzapper counter. During player announcements, `DPLPLA` / `GENPLA` lead into `DSPCRD`, so credits, Atari text, coin mode and bonus interval are correctly visible even though credits are not shown during normal combat. The original language tables supply English, French, German and Spanish messages.

### Skill selection: a reward for ability

A fresh machine shows five choices: 1, 3, 5, 7 and 9. Their bonuses are 0, 6,000, 16,000, 32,000 and 54,000. The original `LEVEL` and `BONPTM` arrays provide 28 possible choices up to level 81. Previous completed levels extend the selection range; the high-score rating setting allows additional unlock thresholds. `INIRAT` and `PRORAT` update the spinner-controlled selection; `RQRDSP` draws a five-column window of miniaturized wells, the highlighted box and countdown. The audible three-second warning comes from the same sound sequencer as normal play. The chosen bonus is deferred until a successful descent, not simply selecting the level. Player 2 chooses independently on the first turn.

### Two players and EAROM

`SWAPEN` preserves enemy population, spike heights and zap usage, alongside each player's lives, score, level and starting bonus. It does not pause an entire live enemy simulation for restoration. On the return to a player, enemies are reinitialized using the remaining population. An eliminated player is skipped. After both are out, `HISCHK` inserts P2 before P1 in the ranking table and adjusts the displaced rank; initials entry begins with the last active player if qualifying. The stored ladder uses packed BCD precision conventions, including the overlapping boundary byte in the longer rank table. A strictly higher result qualifies ahead of lower entries. The default eight entries are 10,101 points each, with initials EJD, DES, RRR, MPH, DFT, SDL, MJP and BEH. The storage order of the source triplets is reversed relative to the displayed order.

An atomic JSON write replaces EAROM persistence. Only the top three completed names/scores are durable, as on the original machine. The other five are session data. `GINICO` uses signed spinner count and byte carry to select letters, including the blank character; the timeout is distinct from the skill-selection countdown. The native ranking and input checks included 8,192 letter cases, 300 single-score insertions and 120 two-player ranking cases. The presentation and ranking logic are distinct from the normal combat simulation.

## 9. Two POKEYs, no prerecorded sound

![Actual sound register traces for simultaneous effects](docs/images/09_pokey_envelopes.png)

*Figure 10. The native sequencer's AUDF and low AUDC volume-nibble values. Firing starts at interrupt 0, an enemy explosion at interrupt 12. The two effects coexist on independent register pairs. This is a register trace, not a recorded sound waveform.*

`ALSOUN.MAC` implements sound as a compact set of envelope records. Each native group contains an initial byte, IRQ hold count, signed/wrapped delta and repeat count. `SNDON` assigns a sound to the relevant register streams; `MODSND` updates them in descending order each interrupt. Odd registers contain distortion in the high nibble and volume in the low nibble. The native arithmetic updates the volume without accidentally changing the distortion bits. Independent register pairs mean effects can play simultaneously, or a new effect can replace only the streams it owns.

| Effect code | Role | Effect code | Role |
| --- | --- | --- | --- |
| LO | Lane movement | EX | Enemy explosion |
| LA | Fire | PU | Pulsar on |
| WP | Bonus / extra life | DI | Player death |
| T2 | Descent | T3 | Space travel |
| ES | Enemy shot | EL | Spike contact |
| SL | Slam switch | S3 | Countdown warning |
| PO | Pulsar off | | |

Two POKEY chips provide eight audio channels, with separate frequency/control register pairs. The runtime sound model adapts the supplied sound-relevant polynomial generators and timer/output model. The current game uses the required AUDCTL=0 modes, not a universal POKEY emulator. IRQ snapshots drive PCM synthesis; the integer sample accounting avoids drift when samples are emitted in chunks. `audio_output.py` queues the PCM via pygame. Register comparisons (316,800 values across isolated, overlapping and retriggered effects) passed against the original sequencer. This verifies the native envelope state, not bit-identical analogue output. Sub-interrupt writes, the precise sound trigger order during gameplay and the analogue response remain potential sources of difference.

## 10. Rendering and intentional scope

![Native equal-axis and optional stretched display comparison](docs/images/11_display_transform.png)

*Figure 11. The same actual square well and claw rendered by the two native viewport transformations. The optional stretch is not asserted to reproduce the exact MAME transform.*

The game works in beam coordinates until final rendering. pygame-ce draws antialiased lines and dots; optional glow is produced by downscaling and adding a blurred-looking enlarged image. A physical colour vector monitor, MAME's independent normalization, and this renderer can all show slightly different line brightness, thickness, apparent shape and screen margins even when their vector coordinates agree. The current release retains the user's preferred equal-axis scaling inside a portrait 3:4 viewport. The alternative `--stretch` changes final viewport mapping only. The optional bezel has a separate layout rectangle and does not change game state.

We deliberately omit AVI recording: it was useful when earlier raster projects compared pixels against MAME, but raster pixel equality is not an appropriate primary test of this vector engine. We also omit original Service Mode's physical ROM, RAM, EAROM, Math Box, switch and monitor diagnostics, plus factory freeze/sales demo test modes. The useful cabinet configuration is supported through command-line settings. Cocktail display rotation is supported with shared controls, not separate physical panels. These are documented choices, not unexplained missing features.

## Verification and known limits

The regression suite is independently runnable without original ROMs. The more specialized comparisons are **development-only** and require the separately extracted original reference archive (`tempest_py_v3.zip` / `tempest_py/`). They use the reference CPU, built program, Math Box or AVG only to validate specific routines; none is imported by the native runtime. The numbers below are the documented development comparisons from the supplied milestone README, and do not imply a new comprehensive MAME parity run.

| Subsystem | Documented targeted comparison | Reproduction / evidence |
| --- | ---: | --- |
| Normal world projection | 57,600 points / 115,200 axis divisions | `tools/compare_projection.py` |
| Later contour fields | 1,764 | `tools/compare_contours.py` |
| Four difficulty settings | 4,680 | `tools/compare_dips.py` |
| MOVCUR / DSPWEL / JPULMO | 34,720 / 1,680 / 648 | `tools/compare_pulsar.py` |
| Player bullet explosion | 672 relative segments | Development trace, retained regression tests |
| Enemy explosion / Fuseball score art | 5,950 relative segments | `tools/compare_enemy_explosion.py` |
| HUD glyphs and layout | 16,452 segments | `tools/compare_hud.py` |
| Two-player HUD | 13,888 segments | `tools/compare_two_player_hud.py` |
| AUTOCU / logo | 4,096 cases / 91,088 segments | `tools/compare_attract.py` |
| Score entry and rank insertion | 8,192 / 300 / 120 | `tools/compare_highscores.py`, `tools/compare_two_player_scores.py` |
| Starting-level screen | 43,292 segments | `tools/extract_skill.py` (extracts data; use a scratch copy) |
| Sound sequence | 316,800 register values | `tools/compare_sound.py` |
| Native regression suite | 180 tests with artwork | `python -m unittest discover -s tests -v` |

For example, from the repository root, with the reference extracted outside the project:

```sh
python tools/compare_contours.py /path/to/tempest_py
python tools/compare_dips.py /path/to/tempest_py
python tools/compare_pulsar.py /path/to/tempest_py
python tools/compare_sound.py /path/to/tempest_py
```

The source extractor scripts write named tables. Run them only in a private scratch copy of the repository, not over a known-good release. `tools/draw_figures.py` requires matplotlib (optional; not a game dependency) and regenerates the figures using the packaged data. The diagrams use readable intensity and layout conventions for inspection, not a claim of photometric arcade CRT equivalence.

### Remaining verification boundaries

- Host `random.Random` replaces the POKEY RANDOM stream. Nymph allocation, CAM scheduling, spawn phase and some chase boundaries are not cycle matched.
- Several graphics use continuous-equivalent scaling, especially Tankers and stars; some clipping/brightness and palette details require a full source audit. The isolated comparisons apply to the specified segment sets, not all rendered frames.
- Death and respawn details, real-game last-life camera shrink, live enemy-charge draining, precise executive handover and countdown timing, and attract sequence phase remain not fully matched at whole-machine level.
- PCM synthesis is register-snapshot based; actual output waveform and analogue filter response are not asserted identical to a cabinet.
- Physical coin pulse timing, independent cocktail controls and the visual rendering of all alternate languages were not fully exercised on Windows/MAME during development. The ordinary play, display, explosions, sounds, attract mode, skill selection and figure-eight behaviour received user visual/play testing; this is not a complete automated live-game run of all 99 levels.

The final native suite was rerun during packaging with the optional bezel present; all 180 tests passed. The packaging environment did not have pygame-ce installed, so no new interactive desktop or sound-output test was performed. The public-ready archive excludes the optional artwork and its test class skips if no pack is present. The gameplay modules are preserved from the approved DIP build, apart from documentation-only changes to package descriptions. These limitations are important: this is a faithful native translation with extensive targeted verification, not a claim of cycle-perfect emulation.

## Source map

| Original Atari module | Interesting routines / data | Native location |
| --- | --- | --- |
| `ALWELG.MAC` | CONTOUR, MOVCUR, FIREPC, COLCHK, SWAPEN, NYMCHA, CAM routines, PROEXP, GENEXP, INIRAT | `combat.py`, `game.py`, `contours.py`, `skill.py`, `death.py`, `enemy_explosion.py` |
| `ALDIS2.MAC` | WORSCR, CASCAL, DSPCUR, DSPWEL, CHPLKI, DSPEXP, COLTAB | `geometry.py`, `tables.py`, `game.py`, `death.py` |
| `ALVROM.MAC` | SPLAT1–6, EXPL1–4, ESHOT1–4, TANKR, FUSE pictures, SCORES | Native artwork and HUD tables |
| `ALEXEC.MAC` | NEWGAM, NEWLIF, ENDLIF, credit/executive state | `attract.py`, `game.py` |
| `ALSCO2.MAC` | HISCHK, GINICO, GETINI, RQRDSP, BOXPRO/LOGPRO, DSPCRD | `highscore.py`, `attract.py`, `hud.py`, `skill.py`, extracted tables |
| `ANVGAN.MAC` / `ALLANG.MAC` | Vector font, localized messages | `hud_tables.py`, `language_tables.py` |
| `ALSOUN.MAC` | SNDON, MODSND, effect envelopes | `sound.py`, `sound_tables.py`, `pokey.py` |
| `ALHAR2.MAC` / `COIN65.MAC` | Input/interrupt and coinage | `spinner.py`, `game.py`, `dips.py` |
| `MBUDOC.DOC` | Original Math Box documentation | `geometry.py` arithmetic; independent reference tests |

The supplied archival build includes older revisions of certain modules. Its assembler/linker selects the appropriate files (notably ALDIS2/ALSCO2/ALHAR2); do not treat every duplicate as active code. The original source and rebuilt ROMs are not included in this release. For provenance, credits and publication caveats, see the [Run Help attribution section](README.md#design-scope-and-attribution).

---

Tempest demonstrates how much can be achieved with a small collection of rules and carefully organized data. A different well, palette, enemy mix, or timing byte can fundamentally change the experience without introducing a new game engine. That economy is worth preserving — along with the small hardware-era peculiarities that make the original game recognizable.
