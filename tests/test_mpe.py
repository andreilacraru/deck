"""Tests for the MPE decoder (no MIDI hardware / library required)."""

from dataclasses import dataclass
from typing import List, Optional

from deck.events import Voice
from deck.mpe import MpeDecoder


@dataclass
class Msg:
    type: str
    channel: int = 0
    note: int = 0
    velocity: int = 0
    control: Optional[int] = None
    value: int = 0
    pitch: int = 0


def make_decoder():
    starts: List[Voice] = []
    updates: List[Voice] = []
    ends: List[Voice] = []
    dec = MpeDecoder(
        on_voice_start=starts.append,
        on_voice_update=updates.append,
        on_voice_end=ends.append,
    )
    return dec, starts, updates, ends


def test_note_on_creates_voice_on_member_channel():
    dec, starts, _, _ = make_decoder()
    dec.handle_message(Msg("note_on", channel=1, note=60, velocity=127))  # ch2

    assert len(starts) == 1
    voice = starts[0]
    assert voice.channel == 2
    assert voice.note == 60
    assert voice.velocity == 1.0
    assert 2 in dec.active_voices()


def test_note_on_on_master_channel_is_ignored():
    dec, starts, _, _ = make_decoder()
    dec.handle_message(Msg("note_on", channel=0, note=60, velocity=127))  # ch1 master
    assert starts == []
    assert dec.active_voices() == {}


def test_zero_velocity_note_on_is_note_off():
    dec, starts, _, ends = make_decoder()
    dec.handle_message(Msg("note_on", channel=1, note=60, velocity=100))
    dec.handle_message(Msg("note_on", channel=1, note=60, velocity=0))
    assert len(ends) == 1
    assert dec.active_voices() == {}


def test_expression_updates_live_voice():
    dec, _, updates, _ = make_decoder()
    dec.handle_message(Msg("note_on", channel=1, note=60, velocity=100))

    dec.handle_message(Msg("aftertouch", channel=1, value=127))
    dec.handle_message(Msg("control_change", channel=1, control=74, value=64))
    dec.handle_message(Msg("pitchwheel", channel=1, pitch=8191))

    assert updates[-3].pressure == 1.0
    assert abs(updates[-2].slide - 64 / 127) < 1e-6
    assert abs(updates[-1].glide - 8191 / 8192) < 1e-6


def test_pitchwheel_negative_glide():
    dec, _, updates, _ = make_decoder()
    dec.handle_message(Msg("note_on", channel=1, note=60, velocity=100))
    dec.handle_message(Msg("pitchwheel", channel=1, pitch=-8192))
    assert updates[-1].glide == -1.0


def test_non_cc74_control_change_ignored():
    dec, _, updates, _ = make_decoder()
    dec.handle_message(Msg("note_on", channel=1, note=60, velocity=100))
    dec.handle_message(Msg("control_change", channel=1, control=1, value=127))  # mod wheel
    assert updates == []


def test_expression_without_active_voice_is_ignored():
    dec, _, updates, _ = make_decoder()
    dec.handle_message(Msg("aftertouch", channel=1, value=127))
    assert updates == []


def test_polyphony_two_channels():
    dec, starts, _, ends = make_decoder()
    dec.handle_message(Msg("note_on", channel=1, note=60, velocity=100))  # ch2
    dec.handle_message(Msg("note_on", channel=2, note=64, velocity=100))  # ch3
    assert set(dec.active_voices()) == {2, 3}

    dec.handle_message(Msg("note_off", channel=1, note=60))
    assert set(dec.active_voices()) == {3}
    assert ends[0].note == 60
