"""Build a portable static site from this repository's catalog and original media."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from http.client import HTTPException
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from feeds import write_feeds


ROOT = Path(__file__).resolve().parent
RELEASE = 'https://github.com/BrclioData/brclio-sss-singles-431/releases/download/originals-v1'
MANIFEST = '.singles-build-files.json'
BUFFER = 1024 * 1024


def selected_works(catalog, selection):
    works = catalog['works']
    if catalog['schema_version'] != 1 or catalog['count'] != len(works) or not works:
        raise ValueError('Invalid catalog version or work count')
    seen = set()
    for work in works:
        work_id = work['work_id']
        if not re.fullmatch(r'[A-Za-z0-9_-]{11}', work_id) or work_id in seen:
            raise ValueError(f'Invalid or duplicate work ID: {work_id}')
        seen.add(work_id)
        if type(work['baseline_vercel_selected']) is not bool:
            raise ValueError(f'Missing baseline selection for {work_id}')
        for kind in ('audio', 'video'):
            media = work[kind]
            fmt = media['format']
            if fmt not in (('webm', 'm4a') if kind == 'audio' else ('mp4',)):
                raise ValueError(f'Unsupported {kind} format for {work_id}: {fmt}')
            if (media['path'] != f'originals/{work_id}/{kind}.{fmt}'
                    or type(media['bytes']) is not int or media['bytes'] <= 0
                    or not re.fullmatch(r'[0-9a-f]{64}', media['sha256'])):
                raise ValueError(f'Invalid {kind} file descriptor for {work_id}')
            if media['storage'] == 'github_release':
                if kind != 'video' or media['download_url'] != f'{RELEASE}/{work_id}.mp4':
                    raise ValueError(f'Unexpected Release location for {work_id}')
            elif media['storage'] != 'git':
                raise ValueError(f'Unknown source for {work_id}: {media["storage"]}')
    if selection == 'all':
        return works
    use_baseline = selection == 'vercel-412'
    return [w for w in works if w['baseline_vercel_selected'] == use_baseline]


def verify(stream, media, output=None):
    digest = hashlib.sha256()
    count = 0
    while chunk := stream.read(BUFFER):
        count += len(chunk)
        if count > media['bytes']:
            raise ValueError(f'Excess bytes in {media["path"]}')
        digest.update(chunk)
        if output is not None:
            output.write(chunk)
    if count != media['bytes'] or digest.hexdigest() != media['sha256']:
        raise ValueError(f'Length or SHA-256 mismatch for {media["path"]}')


def copy_checked(source, target, media):
    try:
        os.link(source, target)
    except OSError:
        shutil.copyfile(source, target)
    with target.open('rb') as stream:
        verify(stream, media)


def fetch_release(media, dest):
    # A new query on retry also obtains a fresh time-limited GitHub asset redirect.
    tmp = dest.with_suffix('.part')
    for attempt in range(4):
        url = media['download_url']
        if attempt:
            url += f'?retry={time.time_ns()}'
        request = Request(url, headers={'User-Agent': 'Brclio-Singles-Build', 'Accept-Encoding': 'identity'})
        try:
            with urlopen(request, timeout=90) as response, tmp.open('wb') as out:
                if response.status != 200:
                    raise ValueError(f'Unexpected response status {response.status}')
                verify(response, media, out)
            tmp.replace(dest)
            return
        except (URLError, TimeoutError, ConnectionError, HTTPException, ValueError) as exc:
            tmp.unlink(missing_ok=True)
            if attempt == 3 or isinstance(exc, HTTPError) and exc.code in (401, 404, 410):
                raise RuntimeError(f'Could not fetch {media["path"]}: {exc}') from exc
            time.sleep(2 ** attempt)


def prepare_media(media, stage, previous_output):
    path = Path(media['path'])
    dest = stage / path
    dest.parent.mkdir(exist_ok=True, parents=True)
    if media['storage'] == 'git':
        source = ROOT / path
        if source.resolve() != source or not source.is_file():
            raise ValueError(f'Missing tracked original: {path}')
        copy_checked(source, dest, media)
    else:
        cached = previous_output / path
        if cached.resolve() == cached and cached.is_file():
            try:
                copy_checked(cached, dest, media)
                return
            except ValueError:
                dest.unlink()
        fetch_release(media, dest)


def owned_output(output):
    """Accept an empty destination or an earlier build containing only managed files."""
    if not output.exists():
        return
    if not output.is_dir():
        raise ValueError(f'Output is not a directory: {output}')
    if not any(output.iterdir()):
        return
    manifest = output / MANIFEST
    if not manifest.is_file() or manifest.is_symlink():
        raise ValueError(f'Nonempty output is not a managed build: {output}. Choose a new --output.')
    owned = json.loads(manifest.read_text(encoding='utf-8'))
    if not isinstance(owned, list) or not all(isinstance(p, str) for p in owned):
        raise ValueError(f'Invalid output manifest: {manifest}')
    expected = {MANIFEST, *owned}
    for p in owned:
        expected.update(parent.as_posix() for parent in Path(p).parents)
    for entry in output.rglob('*'):
        if entry.is_symlink() or entry.relative_to(output).as_posix() not in expected:
            raise ValueError(f'Output contains an unmanaged entry: {entry}. Choose a new --output.')


def build(selection, output, base_url="", release_redirects=False):
    if output.is_symlink():
        raise ValueError('Output cannot be a symbolic link')
    output = output.resolve()
    if (ROOT == output or ROOT.is_relative_to(output)
            or any(output.is_relative_to(ROOT / d) for d in ('originals', 'site', '.git'))):
        raise ValueError('Output overlaps the source repository or website')
    works = selected_works(json.loads((ROOT / 'catalog.json').read_text(encoding='utf-8')), selection)
    if not works:
        raise ValueError(f'No works match selection {selection}')
    output.parent.mkdir(parents=True, exist_ok=True)
    lock = output.parent / f'.{output.name}.build-lock'
    # mkdir is atomic across concurrent builds targeting the same output.
    lock.mkdir()
    try:
        owned_output(output)
        with tempfile.TemporaryDirectory(prefix='.singles-build-', dir=output.parent) as tmp:
            stage = Path(tmp) / 'stage'
            site = ROOT / 'site'
            if (not (site / 'index.html').is_file() or (site / 'originals').exists()
                    or any(p.is_symlink() for p in site.rglob('*'))):
                raise ValueError('Missing index.html or invalid website assets in site/')
            shutil.copytree(site, stage)
            write_feeds(stage, works, base_url, release_redirects)
            media = [work[kind] for work in works for kind in ('audio', 'video')]
            if release_redirects:
                expected = {('/' + f['path'], f['download_url']) for f in media if f['storage'] == 'github_release'}
                config = json.loads((ROOT / 'vercel.json').read_text(encoding='utf-8'))
                actual = {(r['source'], r['destination']) for r in config['redirects'] if r.get('permanent') is False}
                if not expected <= actual:
                    raise ValueError('A Release file has no configured playback redirect.')
                media = [f for f in media if f['storage'] == 'git']
            with ThreadPoolExecutor(max_workers=4) as pool:
                futures = [pool.submit(prepare_media, f, stage, output) for f in media]
                for n, future in enumerate(futures, 1):
                    future.result()
                    if n % 100 == 0 or n == len(futures):
                        print(f'Verified {n}/{len(media)} media files', flush=True)
            managed = sorted(p.relative_to(stage).as_posix() for p in stage.rglob('*') if p.is_file())
            (stage / MANIFEST).write_text(json.dumps(managed, indent=2) + '\n', encoding='utf-8')
            owned_output(output)
            backup = Path(tmp) / 'previous'
            if output.exists():
                output.rename(backup)
            try:
                stage.rename(output)
            except BaseException:
                if backup.exists():
                    backup.rename(output)
                raise
    finally:
        lock.rmdir()
    total = sum(f['bytes'] for f in media)
    print(f'Built {selection} in {output}: {len(works)} works, {total:,} verified media bytes.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selection', choices=('all', 'vercel-412', 'overflow-19'), default='all')
    parser.add_argument('--output', type=Path, default=ROOT / 'dist')
    parser.add_argument('--base-url', default='', help='Canonical https:// origin or site directory for published feed links')
    parser.add_argument('--release-redirects', action='store_true', help='Serve large original MP4s through redirects declared in vercel.json')
    args = parser.parse_args()
    if args.base_url and not re.fullmatch(r"https://[a-zA-Z0-9.-]+(?:/[a-zA-Z0-9_/-]*)?/", args.base_url):
        parser.error('--base-url must be an HTTPS site URL ending in /')
    build(args.selection, args.output, args.base_url, args.release_redirects)


if __name__ == '__main__':
    try:
        main()
    except (KeyError, ValueError, OSError, RuntimeError) as exc:
        sys.exit(f'Build failed: {exc}')
