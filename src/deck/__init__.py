"""Deck — a real-time bridge from Roli MPE controllers to a GrandMA2 console over OSC.

The package is split so that the *pure logic* (MPE decoding and the mapping from
expression to OSC messages) has no native or hardware dependencies and can be
unit-tested anywhere.  Only the I/O edges import ``mido``/``python-rtmidi``
(MIDI) and ``python-osc`` (OSC), and they do so lazily.
"""

__version__ = "0.1.0"

__all__ = ["__version__"]
