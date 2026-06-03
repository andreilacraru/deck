"""Tests for the MPE-voice -> OSC mapping (pure logic)."""

from deck.config import MappingConfig, OscConfig
from deck.events import Voice
from deck.mapping import Mapper


def make_mapper(**mapping_kwargs):
    return Mapper(MappingConfig(**mapping_kwargs), OscConfig())


def test_slot_for_note_wraps_modulo_num_fixtures():
    m = make_mapper(base_note=60, num_fixtures=8)
    assert m.slot_for_note(60) == 0
    assert m.slot_for_note(61) == 1
    assert m.slot_for_note(68) == 0   # wraps
    assert m.slot_for_note(59) == 7   # below base wraps to top


def test_pressure_maps_to_intensity_fader():
    m = make_mapper()
    msgs = m.messages_for_voice(Voice(channel=2, note=60, pressure=1.0))
    by_addr = {x.address: x.value for x in msgs}
    # slot 0 -> intensity exec 201, full press -> 100 (default fader_range)
    assert by_addr["/gma2/page1/fader201"] == 100.0


def test_slide_maps_to_color_and_glide_to_effect():
    m = make_mapper()
    voice = Voice(channel=2, note=61, slide=0.5, glide=0.0)
    by_addr = {x.address: x.value for x in m.messages_for_voice(voice)}
    # note 61 -> slot 1 -> color exec 212, effect exec 222
    assert by_addr["/gma2/page1/fader212"] == 50.0          # slide 0.5 -> 50
    assert by_addr["/gma2/page1/fader222"] == 50.0          # glide 0.0 -> centre 0.5 -> 50


def test_glide_extremes_fold_to_full_range():
    m = make_mapper(intensity_from_pressure=False, color_from_slide=False)
    low = m.messages_for_voice(Voice(channel=2, note=60, glide=-1.0))[0]
    high = m.messages_for_voice(Voice(channel=2, note=60, glide=1.0))[0]
    assert low.value == 0.0
    assert high.value == 100.0


def test_disabled_axes_emit_no_messages():
    m = make_mapper(color_from_slide=False, effect_from_glide=False)
    msgs = m.messages_for_voice(Voice(channel=2, note=60, pressure=1.0, slide=1.0, glide=1.0))
    assert len(msgs) == 1
    assert msgs[0].address == "/gma2/page1/fader201"


def test_release_zeros_intensity():
    m = make_mapper()
    msgs = m.messages_for_release(Voice(channel=2, note=60))
    assert len(msgs) == 1
    assert msgs[0].address == "/gma2/page1/fader201"
    assert msgs[0].value == 0.0


def test_release_respects_zero_on_release_flag():
    m = make_mapper(zero_intensity_on_release=False)
    assert m.messages_for_release(Voice(channel=2, note=60)) == []


def test_fader_range_normalised():
    osc = OscConfig(fader_range=1.0)
    m = Mapper(MappingConfig(), osc)
    msg = m.messages_for_voice(Voice(channel=2, note=60, pressure=1.0))[0]
    assert msg.value == 1.0


def test_custom_template_and_prefix():
    osc = OscConfig(prefix="", fader_template="/exec/{page}/{exec}")
    m = Mapper(MappingConfig(), osc)
    msg = m.messages_for_voice(Voice(channel=2, note=60, pressure=1.0))[0]
    assert msg.address == "/exec/1/201"
