"""Normalised representation of an MPE voice.

A *voice* is a single sounding note on an MPE *member* channel.  Because MPE
puts every simultaneously-played note on its own channel, one voice maps
cleanly to one MIDI channel at a time.

All expression values are normalised so the rest of the app never has to think
about raw 7-bit / 14-bit MIDI ranges:

* ``velocity`` 0.0 .. 1.0   — note-on strike velocity
* ``pressure`` 0.0 .. 1.0   — channel pressure ("press" on a Seaboard)
* ``slide``    0.0 .. 1.0   — CC74 ("slide" / timbre, vertical finger movement)
* ``glide``   -1.0 .. 1.0   — pitch-bend ("glide", horizontal movement), centred at 0.0
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Voice:
    """The live state of one sounding MPE note."""

    channel: int
    note: int
    velocity: float = 0.0
    pressure: float = 0.0
    slide: float = 0.0
    glide: float = 0.0

    def copy(self) -> "Voice":
        return Voice(
            channel=self.channel,
            note=self.note,
            velocity=self.velocity,
            pressure=self.pressure,
            slide=self.slide,
            glide=self.glide,
        )
