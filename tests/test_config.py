"""Tests for config loading / defaults."""

from deck.config import Config


def test_defaults():
    c = Config()
    assert c.osc.host == "127.0.0.1"
    assert c.osc.prefix == "gma2"
    assert c.mapping.num_fixtures == 8
    assert c.midi.member_high == 16


def test_from_dict_partial_overrides_merge_with_defaults():
    c = Config.from_dict({"osc": {"host": "10.0.0.5", "port": 9000}})
    assert c.osc.host == "10.0.0.5"
    assert c.osc.port == 9000
    # untouched fields keep defaults
    assert c.osc.prefix == "gma2"
    assert c.mapping.page == 1


def test_from_dict_empty():
    c = Config.from_dict({})
    assert c.osc.port == 8000


def test_roundtrip_to_dict():
    c = Config.from_dict({"mapping": {"num_fixtures": 4}})
    d = c.to_dict()
    assert d["mapping"]["num_fixtures"] == 4
    assert d["osc"]["fader_template"] == "/{prefix}/page{page}/fader{exec}"
