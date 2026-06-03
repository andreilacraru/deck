"""MIDI input via ``mido`` (which uses CoreMIDI on macOS through python-rtmidi).

``mido`` / ``python-rtmidi`` are imported lazily so the pure-logic modules and
the test suite never need the native library installed.
"""

from __future__ import annotations

import logging
from typing import Callable, List, Optional

log = logging.getLogger("deck.midi")

MessageCallback = Callable[[object], None]


def list_input_ports() -> List[str]:
    import mido  # lazy

    return list(mido.get_input_names())


def _resolve_port(port_name: Optional[str], available: List[str]) -> Optional[str]:
    """Pick a port by case-insensitive substring; ``None`` -> first available."""

    if not available:
        return None
    if not port_name:
        return available[0]
    needle = port_name.lower()
    for name in available:
        if needle in name.lower():
            return name
    return None


class MidiInput:
    """Open a MIDI input port and route messages to a callback."""

    def __init__(self, port_name: Optional[str], callback: MessageCallback) -> None:
        self.requested_name = port_name
        self.callback = callback
        self._port = None

    def open(self) -> str:
        import mido  # lazy

        available = list(mido.get_input_names())
        resolved = _resolve_port(self.requested_name, available)
        if resolved is None:
            raise RuntimeError(
                "No matching MIDI input port found"
                + (f" for '{self.requested_name}'." if self.requested_name else ".")
                + f" Available: {available or '[none]'}"
            )
        # mido invokes this callback from rtmidi's own thread.
        self._port = mido.open_input(resolved, callback=self.callback)
        log.info("Opened MIDI input: %s", resolved)
        return resolved

    def close(self) -> None:
        if self._port is not None:
            self._port.close()
            self._port = None
