"""Command-line entry point for the Deck MPE -> GrandMA2 bridge."""

from __future__ import annotations

import argparse
import logging
import sys
import time

from .app import Bridge
from .config import Config
from .osc_client import OscClient


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="deck",
        description="Bridge a Roli MPE controller to a GrandMA2 console over OSC.",
    )
    p.add_argument("-c", "--config", help="Path to a YAML config file.")
    p.add_argument("--list-ports", action="store_true",
                   help="List available MIDI input ports and exit.")
    p.add_argument("--dry-run", action="store_true",
                   help="Print OSC messages instead of sending them.")
    p.add_argument("--simulate", action="store_true",
                   help="Generate a synthetic MPE gesture instead of reading MIDI.")

    # Common overrides (take precedence over the config file).
    p.add_argument("--port", help="MIDI input port name (substring match).")
    p.add_argument("--host", help="OSC destination host (the console).")
    p.add_argument("--osc-port", type=int, help="OSC destination UDP port.")
    p.add_argument("--prefix", help="GrandMA2 OSC prefix.")
    p.add_argument("-v", "--verbose", action="store_true", help="Debug logging.")
    return p


def load_config(args: argparse.Namespace) -> Config:
    config = Config.from_file(args.config) if args.config else Config()
    if args.port is not None:
        config.midi.port_name = args.port
    if args.host is not None:
        config.osc.host = args.host
    if args.osc_port is not None:
        config.osc.port = args.osc_port
    if args.prefix is not None:
        config.osc.prefix = args.prefix
    return config


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    log = logging.getLogger("deck")

    if args.list_ports:
        try:
            from .midi_input import list_input_ports
        except Exception as exc:  # pragma: no cover - import edge
            print(f"Could not load MIDI backend: {exc}", file=sys.stderr)
            return 2
        ports = list_input_ports()
        if not ports:
            print("No MIDI input ports found.")
        else:
            print("Available MIDI input ports:")
            for name in ports:
                print(f"  - {name}")
        return 0

    config = load_config(args)
    osc = OscClient(config.osc.host, config.osc.port, dry_run=args.dry_run)
    bridge = Bridge(config, osc)

    log.info("OSC target: %s:%d (prefix '%s', page %d)%s",
             config.osc.host, config.osc.port, config.osc.prefix,
             config.mapping.page, "  [DRY RUN]" if args.dry_run else "")

    if args.simulate:
        from .simulator import play_gesture

        log.info("Simulating an MPE gesture on note %d ...", config.mapping.base_note)
        play_gesture(bridge.handle_midi, base_note=config.mapping.base_note)
        log.info("Done.")
        return 0

    from .midi_input import MidiInput

    midi = MidiInput(config.midi.port_name, bridge.handle_midi)
    try:
        midi.open()
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        print("Tip: run 'deck --list-ports' to see what's connected.", file=sys.stderr)
        return 1

    log.info("Bridging — press Ctrl+C to stop.")
    try:
        while True:
            time.sleep(0.1)
    except KeyboardInterrupt:
        log.info("Stopping.")
    finally:
        midi.close()
        osc.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
