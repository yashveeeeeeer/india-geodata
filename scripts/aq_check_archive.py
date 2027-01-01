"""Check downloaded release files before folding or discarding local observations."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from aq_publish import REPO


def digest(path):
    with path.open("rb") as stream:
        return "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()


def check_download(folder, assets):
    expected = {a["name"]: a["digest"] for a in assets
                if a["name"].startswith("aq-") and a["name"].endswith(".parquet")}
    actual = {file.name: digest(file) for file in folder.glob("aq-*.parquet")}
    changed = [name for name in sorted(actual.keys() | expected.keys())
               if name not in actual or actual[name] != expected.get(name)]
    if changed or not expected:
        raise ValueError(f"Empty or changed aq-live archive. Check the release and retry: {changed}")
    print(f"Verified {len(actual)} aq-live assets against release digests")


def check_upload(file):
    # Compare the returned bytes with the producer's own file. The release
    # can change between the upload and this check if another writer runs.
    with TemporaryDirectory() as folder:
        subprocess.run(["gh", "release", "download", "aq-live", "--repo", REPO,
                        "--pattern", file.name, "--dir", folder], check=True, timeout=180)
        if digest(Path(folder) / file.name) != digest(file):
            raise ValueError(f"Archive readback differs for {file.name}. Preserve the snapshots.")
    print(f"Verified aq-live download of {file.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group(required=True)
    options.add_argument("--download", type=Path, help="Full archive folder for daily replay")
    options.add_argument("--uploaded", type=Path, help="Local file to compare against a fresh download")
    args = parser.parse_args()
    if args.uploaded:
        check_upload(args.uploaded)
    else:
        release = subprocess.check_output(["gh", "api", f"repos/{REPO}/releases/tags/aq-live"], timeout=90)
        check_download(args.download, json.loads(release)["assets"])
