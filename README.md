# Tempest (1981) — Native Python

A source-led translation of Atari's colour-vector arcade game into readable Python game logic. Play all 99 numbered levels, with the original sixteen well designs, five enemy families, dual POKEY sound, skill selection, alternating two-player games and attract mode.

**No 6502 emulator, executable ROM, vector PROM or virtual arcade board is required.** The native game uses named geometry, artwork and behaviour tables derived from the original Atari source. The CPU/AVG reference used during development stays outside the runtime.

![The original sixteen wells, rendered by the native engine](docs/images/01_well_atlas.png)

[Technical deep dive — architecture, original algorithms, artwork and verification](TECHNICAL.md)

## Quick start

Use Python 3.14 (the Windows development environment used Python 3.14.3 and pygame-ce 2.5.8). Install the dependencies once:

```sh
python -m pip install -r requirements.txt
python play.py
```

Windows: double-click **Play_Tempest.bat** to launch the attract cycle with glow enabled. No shell needs to be opened manually. The same launcher accepts command-line options. On macOS/Linux, use `python play.py` from the repository directory; those platforms were not separately tested with a graphical display.

Press **5, then 1** for a one-player game, or **5 twice, then 2** for an alternating two-player game. On the RATE YOURSELF screen, spin to choose a starting level and press Fire to confirm. The starting bonus is earned only after successfully clearing the selected well and travelling down it. Default gameplay: three lives, bonus life every 20,000 points, Medium1 difficulty, one coin per credit, English, upright cabinet. The game continues at level 99 with randomized geometry and difficulty selection.

## Controls

| Key / device | Action |
| --- | --- |
| Mouse / USB spinner / trackball | Rotate claw (relative mouse movement) |
| Mouse wheel | Rotate claw; 16 counts per notch at 1× |
| Left / Right or A / D | Keyboard spinner |
| Ctrl / Space / left mouse button | Fire; confirm a skill selection or initial |
| Shift / right mouse button | Superzapper; also confirms selections |
| 5 / 6 | Left / right coin chute |
| 1 / Enter | One-player start |
| 2 | Two-player start (two credits or free play) |
| F1 | Toggle development HUD (off normally) |
| F2 | Settings; Left/Right sensitivity, F free play, S save |
| F3 | Reset (normal launch returns to attract) |
| F5 | Pause |
| F10 | Toggle optional artwork |
| F11 | Fullscreen |
| F12 | Save screenshot in `screenshots/` |
| G | Toggle phosphor-style glow |
| [ / ] | Decrease / increase spinner sensitivity |
| M | Release / recapture mouse |
| Page Up / Page Down | Development level browsing |
| Esc | Close settings or quit |

A real rotary controller that reports mouse movement or wheel events works with the same input path. The multiplier is applied before the original spinner count limits; keyboard speed is independent. Try `--spinner-sensitivity 4` for a slow USB spinner, then adjust with `[` and `]`. Press F2 and S to save it. Supported range: 0.25×–64×.

## Display and sound

The default is a portrait 3:4 viewport with **equal horizontal and vertical beam scaling**, deliberately retaining the natural proportions of the underlying vectors. `--stretch` selects the alternative stretched display. It is not a requirement for authentic game logic. Glow is optional (`--glow` or G); `--mute` disables sound. Real-time synthesis uses NumPy and pygame-ce, without external audio samples.

Optional bezel: place a supported `tempest.zip` in `artwork/` (see [artwork instructions](artwork/README.md)). F10 toggles it, and `Play_Bezel.bat` launches fullscreen with the artwork. The game runs without a bezel. `--bezel PATH` accepts a supported MAME artwork ZIP or transparent PNG. Only the single selected Krakerman / Arcade Xperience bezel was used for the final development setup. The artwork is supplied separately because its redistribution rights have not been established.

## Cabinet / DIP options

Specify these flags after `python play.py` or `Play_Tempest.bat`. F2 then S saves the active command-line configuration to JSON; it is not a complete graphical DIP editor.

| Option | Values | Default |
| --- | --- | --- |
| `--coinage` | `1c1c`, `2c1c`, `1c2c`, `free` | `1c1c` |
| `--left-coin` | 1, 2 | 1 |
| `--right-coin` | 1, 4, 5, 6 | 1 |
| `--bonus-coins` | `none`, `1-each-2`, `1-each-3`, `1-each-4`, `2-each-4`, `1-each-5` | `none` |
| `--minimum` | 1, 2 | 1 |
| `--language` | `english`, `french`, `german`, `spanish` | `english` |
| `--bonus` | 0, 10000, 20000, 30000, 40000, 50000, 60000, 70000 | 20000 |
| `--lives` | 2, 3, 4, 5 | 3 |
| `--cabinet` | `upright`, `cocktail` | `upright` |
| `--difficulty` | `easy`, `medium1`, `medium2`, `hard` | `medium1` |
| `--rating` | `standard`, `high-score` | `standard` |

`--freeplay` is an alias for free coinage; `--no-freeplay` exits free coinage. `--skill-score-unlock` is an alias for high-score rating. Both Medium DIP combinations take the same original difficulty branch. Cocktail mode rotates the player-two display; it does not emulate separate physical control panels. Language text uses the original Atari vector messages. Service mode and the diagnostic-only freeze/sales features are intentionally omitted.

Example launches:

```bat
Play_Tempest.bat --bonus 10000 --bonus-coins 1-each-5
Play_Tempest.bat --difficulty easy --lives 5 --freeplay
Play_Tempest.bat --difficulty hard --lives 2
Play_Tempest.bat --spinner-sensitivity 8 --fullscreen
```

## High scores and settings

The original eight-entry ladder is visible during attract and initials entry. Only the top three completed entries persist, corresponding to Atari's original EAROM policy. Use the spinner to change a letter; Fire or Superzapper confirms it. In a two-player game, qualification occurs once both players have finished. Demo scores never enter the table.

| Local file | Contents |
| --- | --- |
| `tempest_settings.json` | Saved display, spinner and DIP settings |
| `tempest_highscores.json` | Top three completed entries |
| `screenshots/` | F12 captures |

These are ignored by Git. Back them up before replacing your local game folder. Reset/relaunch resets the lower five session scores. Development direct-start games do not write the arcade high-score file.

## Development and test options

These options bypass ordinary credits/skill selection where applicable. They are useful for inspecting late waves and artwork, not for earning a high score.

```bat
Play_Invincible.bat --level 17
Play_Tempest.bat --level 65
Play_Tempest.bat --level 99 --invincible
python play.py --death-test bullet
python play.py --headless --combat --level 4 --frames 1200 --fire
python play.py --help
```

Additional flags: `--preview`, `--combat`, `--transition`, `--spikes`, `--death-test bullet/capture/fuseball/pulsar/spike`, `--highscore-test`, `--attract-seed`, `--spin`, `--frames`, `--fire`, `--window WIDTHxHEIGHT`, `--key-speed`, `--no-bezel`, `--bezel-view`. Optional Windows test launchers are under `tools/launchers/`, including the original sound audition, explosion, attract and high-score tests. The high-score test uses an in-memory table.

Run the regression suite:

```sh
python -m unittest discover -s tests -v
```

The final development build passed 180 tests with the optional artwork present. Without it, the artwork-dependent test class is skipped. The remaining tests need no ROM or reference archive. Headless tests and targeted source-level comparisons are not a claim of complete frame-by-frame parity. See [verification and known limitations](TECHNICAL.md#verification-and-known-limits).

## Repository layout

```text
play.py                  Launch entry point
Play_Tempest.bat         Windows launcher (glow)
Play_Bezel.bat           Fullscreen launcher, optional artwork
Play_Invincible.bat      Development launcher
requirements.txt         Runtime dependencies
README.md                Run help
TECHNICAL.md             Illustrated technical deep dive
tempest/                 Native game, vector, audio and data modules
docs/images/             Technical illustrations
tests/                   Native regression tests
tools/                   Optional reference comparisons and figure generator
artwork/README.md        Instructions for separately supplied artwork
```

## Design scope and attribution

This is a native source translation, not an official Atari release or a general-purpose emulator. Service-mode diagnostics are not useful for this architecture, and AVI recording was deliberately omitted: vector segment coordinates and original algorithms are more useful than raster pixel differences. No public-domain or open-source status is asserted for Atari's original source or artwork.

Original game and technical design: Atari, 1981; Dave Theurer and the original Atari development team. Development reference: the supplied archival Atari MAC65 source and reference build in `tempest_py_v3.zip`, with its assembler, CPU/AVG and Math Box models; MAME 0.289 was used for visual and gameplay checks. The native implementation and its tables are derived from those materials. Atari and Tempest names and original creative assets remain the property of their respective rights holders. The source archive is prepared for a GitHub repository layout, not a guarantee of permission to publish derivative content. No licence for upstream material has been inferred; verify applicable permissions before making a repository public.
