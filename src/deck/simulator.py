"""Generate synthetic MPE messages so the bridge can be exercised without a Roli.

Useful for trying out OSC mappings against a console (or in ``--dry-run``) when
no hardware is to hand.  Produces a small ``mido``-compatible message object so
nothing here depends on ``mido`` being importable.
"""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from typing import Optional


@dataclass
class FakeMessage:
    """Duck-typed stand-in for ``mido.Message`` (channel is 0-based)."""

    type: str
    channel: int = 0
    note: int = 0
    velocity: int = 0
    control: Optional[int] = None
    value: int = 0
    pitch: int = 0


def play_gesture(handle_midi, base_note: int = 60, duration: float = 4.0,
                 step: float = 0.02) -> None:
    """Play one expressive note: press swells, slide sweeps, glide wobbles.

    ``handle_midi`` is called with successive :class:`FakeMessage` objects, the
    same entry point the real MIDI input uses.
    """

    channel = 1  # 0-based -> MPE member channel 2
    handle_midi(FakeMessage("note_on", channel=channel, note=base_note, velocity=100))

    t = 0.0
    while t < duration:
        frac = t / duration
        pressure = int(127 * math.sin(math.pi * frac))                 # swell up then down
        slide = int(127 * frac)                                        # ramp slide
        bend = int(8191 * math.sin(2 * math.pi * frac))                # wobble glide

        handle_midi(FakeMessage("aftertouch", channel=channel, value=pressure))
        handle_midi(FakeMessage("control_change", channel=channel, control=74, value=slide))
        handle_midi(FakeMessage("pitchwheel", channel=channel, pitch=bend))

        time.sleep(step)
        t += step

    handle_midi(FakeMessage("note_off", channel=channel, note=base_note))
