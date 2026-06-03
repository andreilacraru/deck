# Deck — Roli MPE → GrandMA2 bridge

Play light like an instrument. **Deck** reads the **MPE** (MIDI Polyphonic
Expression) feed from a Roli controller — Seaboard, Lightpad Block, Seaboard
Block — and translates each note's expression into **OSC** messages that drive
executor faders on a **GrandMA2** console.

```
 Roli (MPE)            Deck                         GrandMA2
┌──────────┐   MIDI   ┌───────────────────────┐  OSC/UDP  ┌──────────┐
│ Seaboard │ ───────▶ │ decode → map → send   │ ────────▶ │ console  │
└──────────┘ CoreMIDI └───────────────────────┘           └──────────┘
```

## How the mapping works

Every Roli note carries four independent dimensions. Deck maps them like this:

| MPE dimension            | MIDI source            | Drives on GrandMA2            |
| ------------------------ | ---------------------- | ----------------------------- |
| **Note pitch**           | note number            | *which fixture slot* is selected |
| **Press** (pressure)     | channel aftertouch     | intensity / dimmer fader      |
| **Slide** (CC74)         | CC 74                  | colour / position fader       |
| **Glide** (pitch-bend)   | per-note pitch-bend    | effect parameter fader        |

Because MPE puts every simultaneously-held note on its own MIDI channel
(2–16 by default), Deck tracks each note as an independent **voice** — so chords
light up multiple fixtures at once, each responding to its own finger.

Each note selects a **fixture slot** from its pitch (`note - base_note`, wrapped
modulo `num_fixtures`). A slot owns three executors — one per expression axis —
addressed as `<bank base> + slot` on a configurable page.

## Install

Requires Python 3.9+. On **macOS**, `python-rtmidi` builds against CoreMIDI, so
your Roli appears automatically once it's connected (USB or Bluetooth).

```bash
git clone <this repo> && cd deck
python3 -m venv .venv && source .venv/bin/activate
pip install -e .            # or: pip install -r requirements.txt
```

## Quick start

```bash
# 1. See which MIDI ports are visible (connect your Roli first):
deck --list-ports

# 2. Try the mapping with no hardware and no console — prints OSC instead:
deck --simulate --dry-run

# 3. Run for real against a console at 192.168.0.10:
deck --host 192.168.0.10 --port 8000 --prefix gma2 --port "Seaboard"

# Or drive everything from a config file:
cp config.example.yaml config.yaml   # then edit
deck --config config.yaml
```

`--dry-run` works with real MIDI too — play your Roli and watch the OSC messages
that *would* be sent, which is the fastest way to dial in your mapping.

## Configuring the GrandMA2 side

On the console, enable OSC and point it at the machine running Deck:

1. **Setup → Console → Network → OSC** (location varies slightly by version).
2. Turn the OSC **input** on and note the **port** (Deck defaults to `8000`).
3. Set an **OSC prefix** (Deck defaults to `gma2`) — or leave it empty and set
   `prefix: ""` in your config.
4. Make sure Deck's machine and the console are on the same network/subnet.

> **Address format & value range are configurable on purpose.** GrandMA2's OSC
> fader address and its `FaderRange` can differ between firmware versions and
> setups. Deck defaults to `/{prefix}/page{page}/fader{exec}` with a 0–100 value
> range, but if your console expects something else, change `fader_template`
> and `fader_range` in the config — no code changes needed. Use `--dry-run` to
> confirm the exact strings before going live.

### Mapping notes to executors

With the defaults, playing middle C (note 60) selects **slot 0**, which drives:

* `/gma2/page1/fader201` — intensity (from press)
* `/gma2/page1/fader211` — colour (from slide)
* `/gma2/page1/fader221` — effect (from glide)

The next semitone up (note 61) is slot 1 → execs 202 / 212 / 222, and so on.
So in this default layout you'd assign executors **201–208** to your fixture
intensities, **211–218** to colour, and **221–228** to effects on page 1. Adjust
`num_fixtures`, `base_note` and the three `*_exec_base` values to fit your show.

## Configuration reference

See [`config.example.yaml`](config.example.yaml) for every option with comments.
Highlights:

```yaml
osc:
  host: "127.0.0.1"     # console IP (127.0.0.1 for grandMA2 onPC on this machine)
  port: 8000
  prefix: "gma2"
  fader_template: "/{prefix}/page{page}/fader{exec}"
  fader_range: 100.0    # OSC value for a 100% fader (set 1.0 if normalised)

mapping:
  page: 1
  base_note: 60
  num_fixtures: 8
  intensity_from_pressure: true   # turn any axis off independently
  color_from_slide: true
  effect_from_glide: true
  intensity_exec_base: 201
  color_exec_base: 211
  effect_exec_base: 221
```

CLI flags `--host`, `--osc-port`, `--prefix`, `--port` override the config file.

## Design / project layout

The pure logic has **no native or hardware dependencies**, so it's fully
unit-tested; only the I/O edges import `mido`/`python-rtmidi` and `python-osc`,
and they do so lazily.

```
src/deck/
  events.py       Voice — normalised per-note state (0..1 expression values)
  mpe.py          MpeDecoder — raw MIDI → voice start/update/end callbacks
  mapping.py      Mapper — voice → OSC fader messages (pure, testable)
  config.py       Config dataclasses + YAML loading
  osc_client.py   python-osc wrapper (+ dry-run)
  midi_input.py   mido/CoreMIDI input
  simulator.py    synthetic MPE gesture for hardware-free testing
  app.py          Bridge — wires decode → map → send
  __main__.py     CLI
tests/            unit tests for decoder, mapping, config
```

## Testing

```bash
pip install pytest
pytest -q
```

## Roadmap ideas

* Velocity → flash/bump, note-off → executor "off" key presses.
* Master-channel pressure as a global dimmer / grand master.
* Optional sACN / Art-Net output backend (the mapping layer is backend-agnostic).
* A small status TUI showing live voices and the faders they're driving.

## License

MIT
