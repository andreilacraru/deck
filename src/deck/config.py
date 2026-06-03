"""Configuration model and loading.

Everything the bridge needs is described by :class:`Config`, which has sensible
defaults so the app runs with an empty/!missing config file.  Values can come
from a YAML file and/or be overridden on the command line.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, Optional


@dataclass
class MidiConfig:
    # Substring matched against available input port names. ``None`` -> first port.
    port_name: Optional[str] = None
    master_channel: int = 1
    member_low: int = 2
    member_high: int = 16


@dataclass
class OscConfig:
    host: str = "127.0.0.1"
    port: int = 8000
    prefix: str = "gma2"
    # Address template. Available fields: {prefix} {page} {exec}.
    # GrandMA2's default OSC fader address looks like /gma2/page1/fader201.
    fader_template: str = "/{prefix}/page{page}/fader{exec}"
    # OSC value that corresponds to a fader at 100%. GrandMA2 commonly uses
    # 0-100 (percent). Set to 1.0 if your console's FaderRange is normalised.
    fader_range: float = 100.0


@dataclass
class MappingConfig:
    """How MPE expression is mapped onto GrandMA2 executors.

    Each played note selects a *fixture slot* (0 .. ``num_fixtures`` - 1) from the
    note number.  Every slot owns up to three executors — one per expression axis
    — addressed as ``<base>_exec_base + slot`` on the given page.
    """

    page: int = 1
    base_note: int = 60          # MIDI note that maps to slot 0 (middle C)
    num_fixtures: int = 8        # number of fixture slots; notes wrap modulo this

    # Enable / disable each expression axis independently.
    intensity_from_pressure: bool = True
    color_from_slide: bool = True
    effect_from_glide: bool = True

    # First executor of each bank; slot N uses base + N.
    intensity_exec_base: int = 201
    color_exec_base: int = 211
    effect_exec_base: int = 221

    # When a note is released, drive its intensity fader back to 0.
    zero_intensity_on_release: bool = True


@dataclass
class Config:
    midi: MidiConfig = field(default_factory=MidiConfig)
    osc: OscConfig = field(default_factory=OscConfig)
    mapping: MappingConfig = field(default_factory=MappingConfig)

    # ------------------------------------------------------------------
    @classmethod
    def from_dict(cls, data: Optional[Dict[str, Any]]) -> "Config":
        data = data or {}
        return cls(
            midi=MidiConfig(**(data.get("midi") or {})),
            osc=OscConfig(**(data.get("osc") or {})),
            mapping=MappingConfig(**(data.get("mapping") or {})),
        )

    @classmethod
    def from_file(cls, path: str) -> "Config":
        import yaml  # local import keeps PyYAML optional until actually used

        with open(path, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh)
        return cls.from_dict(data)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)
