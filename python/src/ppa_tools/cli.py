"""Komut satırı: `python -m ppa_tools <komut>`"""

from __future__ import annotations

import argparse
import importlib
import logging

# Her modül `add_cli(alt_parserlar)` fonksiyonu ile kendi komutunu kaydeder.
MODULLER = [
    "ppa_tools.synthetic",
    "ppa_tools.ot_ingest",
    "ppa_tools.star_schema",
    "ppa_tools.task_merge",
    "ppa_tools.meeting_actions",
    "ppa_tools.usage_metrics",
]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="ppa", description="Power Platform süreç otomasyonu araçları")
    parser.add_argument("-v", "--verbose", action="store_true")
    alt = parser.add_subparsers(dest="komut", required=True)
    for ad in MODULLER:
        importlib.import_module(ad).add_cli(alt)

    a = parser.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.WARNING,
                        format="%(levelname)s %(name)s: %(message)s")
    return a.func(a)
