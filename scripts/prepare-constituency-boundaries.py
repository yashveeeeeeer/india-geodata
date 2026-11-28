#!/usr/bin/env python3
"""Prepare the fixed boundary editions used by the crosswalk and nightlights."""

import argparse
import json
from pathlib import Path

from constituency_data import prepare_boundaries

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--ac", type=Path, required=True, help="Susewind AC 2014 GeoParquet")
parser.add_argument("--output", type=Path, required=True)
args = parser.parse_args()
print(json.dumps(prepare_boundaries(args.ac, args.output), indent=2))
