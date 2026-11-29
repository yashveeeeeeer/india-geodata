"""Download dated Geofabrik India PBFs and the GHSL urban-centre source archive."""
import argparse
import concurrent.futures
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen


def ranged_download(url, partial):
    """Bounded requests also avoid proxies buffering multi-gigabyte responses."""
    with urlopen(Request(url, method='HEAD'), timeout=60) as response:
        size = int(response.headers['Content-Length'])
        modified = response.headers.get('Last-Modified')
    chunks = partial.with_name(partial.name + '.chunks')
    chunks.mkdir(exist_ok=True)
    block = 16 * 1024 * 1024
    def part(start):
        end = min(start + block, size) - 1
        path = chunks / str(start)
        if path.exists() and path.stat().st_size == end - start + 1:
            return path
        for attempt in range(3):
            try:
                with urlopen(Request(url, headers={'Range': f'bytes={start}-{end}'}), timeout=120) as response:
                    assert response.status == 206
                    assert response.headers['Content-Range'] == f'bytes {start}-{end}/{size}'
                    data = response.read()
                assert len(data) == end - start + 1
                path.write_bytes(data)
                return path
            except Exception:
                if attempt == 2:
                    raise
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        parts = list(pool.map(part, range(0, size, block)))
    with partial.open('wb') as out:
        for path in parts:
            out.write(path.read_bytes())
    return size, modified


def fetch(url, folder, kind, version):
    path = folder / url.rsplit('/', 1)[1]
    receipt = path.with_name(path.name + '.source.json')
    if receipt.exists():
        info = json.loads(receipt.read_text(encoding='utf-8'))
        with path.open('rb') as stream:
            assert hashlib.file_digest(stream, 'sha256').hexdigest() == info['sha256']
        return info
    partial = path.with_name(path.name + '.partial')
    print('Downloading ' + url, flush=True)
    digest, md5, size = hashlib.sha256(), hashlib.md5(), 0
    if kind == 'power':
        expected, modified = ranged_download(url, partial)
    else:
        with urlopen(url, timeout=120) as response, partial.open('wb') as out:
            expected = response.headers.get('Content-Length')
            modified = response.headers.get('Last-Modified')
            while chunk := response.read(4 * 1024 * 1024):
                out.write(chunk)
    with partial.open('rb') as stream:
        while chunk := stream.read(4 * 1024 * 1024):
            digest.update(chunk)
            md5.update(chunk)
            size += len(chunk)
    assert not expected or size == int(expected), 'Incomplete download'
    info = dict(url=url, file=path.name, kind=kind, version=version,
                retrieved_utc=datetime.now(timezone.utc).isoformat(),
                bytes=size, sha256=digest.hexdigest(), last_modified=modified)
    if kind == 'power':
        with urlopen(url + '.md5', timeout=60) as response:
            checksum = response.read()
        assert md5.hexdigest() == checksum.decode().split()[0], 'Geofabrik checksum mismatch'
        path.with_name(path.name + '.md5').write_bytes(checksum)
        info['source_md5'] = md5.hexdigest()
    partial.replace(path)
    receipt.write_text(json.dumps(info, indent=2) + '\n', encoding='utf-8')
    print(f'Complete {path.name}: {size:,} bytes', flush=True)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--osm-dates', nargs='+', required=True, help='YYYY-MM-DD source editions')
    parser.add_argument('--ghsl-version', default='1.2')
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    jobs = []
    for date in args.osm_dates:
        stamp = datetime.strptime(date, '%Y-%m-%d').strftime('%y%m%d')
        jobs.append((f'https://download.geofabrik.de/asia/india/india-{stamp}.osm.pbf', 'power', date))
    vdir, vfile = args.ghsl_version.replace('.', '-'), args.ghsl_version.replace('.', '_')
    ghsl = ('https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/GHSL/GHS_UCDB_GLOBE_R2024A/'
            'GHS_UCDB_REGION_R2024A/GHS_UCDB_REGION_CENTRAL_AND_SOUTHERN_ASIA_R2024A/'
            f'V{vdir}/GHS_UCDB_REGION_CENTRAL_AND_SOUTHERN_ASIA_R2024A_V{vfile}.zip')
    jobs.append((ghsl, 'urban', 'R2024A v' + args.ghsl_version))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        futures = [pool.submit(fetch, url, args.output, kind, version) for url, kind, version in jobs]
        sources = [f.result() for f in futures]
    (args.output / 'sources.json').write_text(json.dumps({'sources': sources}, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
