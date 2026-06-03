"""MPE decoder: turn a stream of raw MIDI messages into per-note voice events.

The decoder is deliberately free of any MIDI *library* dependency.  It consumes
duck-typed message objects that expose the same attributes as ``mido.Message``
(``type``, ``channel``, ``note``, ``velocity``, ``control``, ``value``,
``pitch``), so it can be driven equally by real hardware (via ``mido``) or by
plain fakes in tests / the simulator.

MPE recap
---------
A Roli controller in its default *lower zone* layout uses MIDI channel 1 as the
master channel and channels 2-16 as per-note *member* channels.  Each new note
is assigned to a member channel; that channel's pitch-bend, channel-pressure and
CC74 then describe that one note's glide, press and slide respectively.  When the
note is released the channel is freed for reuse.
"""

from __future__ import annotations

from typing import Callable, Dict, Optional

from .events import Voice

# Maximum magnitudes of the raw MIDI ranges, used for normalisation.
_VEL_MAX = 127.0
_CC_MAX = 127.0
_PRESSURE_MAX = 127.0
_BEND_MAX = 8192.0  # mido pitch range is -8192 .. 8191

# Roli's "slide" / timbre lives on CC74 (the MPE-standard "third dimension").
CC_SLIDE = 74

VoiceCallback = Callable[[Voice], None]


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


class MpeDecoder:
    """Decode MIDI messages into normalised :class:`Voice` lifecycle callbacks.

    Three callbacks are emitted:

    * ``on_voice_start(voice)`` — a member channel received a note-on
    * ``on_voice_update(voice)`` — pressure / slide / glide changed for a live voice
    * ``on_voice_end(voice)``   — the note was released (or zero-velocity note-on)
    """

    def __init__(
        self,
        master_channel: int = 1,
        member_low: int = 2,
        member_high: int = 16,
        on_voice_start: Optional[VoiceCallback] = None,
        on_voice_update: Optional[VoiceCallback] = None,
        on_voice_end: Optional[VoiceCallback] = None,
    ) -> None:
        # Channels here are 1-based to match how musicians/manuals talk about MPE.
        self.master_channel = master_channel
        self.member_low = member_low
        self.member_high = member_high
        self.on_voice_start = on_voice_start
        self.on_voice_update = on_voice_update
        self.on_voice_end = on_voice_end

        # One live voice per member channel (MPE = one note per channel).
        self._voices: Dict[int, Voice] = {}

    # -- public API ---------------------------------------------------------

    def is_member_channel(self, channel_1based: int) -> bool:
        return self.member_low <= channel_1based <= self.member_high

    def active_voices(self) -> Dict[int, Voice]:
        return dict(self._voices)

    def handle_message(self, msg) -> None:
        """Feed one ``mido``-style message through the decoder."""

        mtype = getattr(msg, "type", None)
        if mtype is None:
            return

        # mido channels are 0-based; MPE talk is 1-based.
        channel = getattr(msg, "channel", 0) + 1

        if mtype == "note_on":
            if getattr(msg, "velocity", 0) > 0:
                self._note_on(channel, msg.note, msg.velocity)
            else:
                # Running-status note-on with velocity 0 == note-off.
                self._note_off(channel, msg.note)
        elif mtype == "note_off":
            self._note_off(channel, msg.note)
        elif mtype == "pitchwheel":
            self._update_glide(channel, getattr(msg, "pitch", 0))
        elif mtype == "aftertouch":
            self._update_pressure(channel, getattr(msg, "value", 0))
        elif mtype == "control_change" and getattr(msg, "control", None) == CC_SLIDE:
            self._update_slide(channel, getattr(msg, "value", 0))

    # -- internals ----------------------------------------------------------

    def _note_on(self, channel: int, note: int, velocity: int) -> None:
        if not self.is_member_channel(channel):
            return
        voice = Voice(
            channel=channel,
            note=note,
            velocity=_clamp(velocity / _VEL_MAX, 0.0, 1.0),
        )
        self._voices[channel] = voice
        if self.on_voice_start:
            self.on_voice_start(voice.copy())

    def _note_off(self, channel: int, note: int) -> None:
        voice = self._voices.get(channel)
        if voice is None or voice.note != note:
            return
        del self._voices[channel]
        if self.on_voice_end:
            self.on_voice_end(voice.copy())

    def _update_glide(self, channel: int, pitch: int) -> None:
        voice = self._voices.get(channel)
        if voice is None:
            return
        voice.glide = _clamp(pitch / _BEND_MAX, -1.0, 1.0)
        if self.on_voice_update:
            self.on_voice_update(voice.copy())

    def _update_pressure(self, channel: int, value: int) -> None:
        voice = self._voices.get(channel)
        if voice is None:
            return
        voice.pressure = _clamp(value / _PRESSURE_MAX, 0.0, 1.0)
        if self.on_voice_update:
            self.on_voice_update(voice.copy())

    def _update_slide(self, channel: int, value: int) -> None:
        voice = self._voices.get(channel)
        if voice is None:
            return
        voice.slide = _clamp(value / _CC_MAX, 0.0, 1.0)
        if self.on_voice_update:
            self.on_voice_update(voice.copy())
