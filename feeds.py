"""Build player feeds and human-readable links from the same selection."""
import csv
import html
import json
from pathlib import Path
from urllib.parse import urljoin


MIME_TYPES = {'webm': 'audio/webm', 'm4a': 'audio/mp4', 'mp4': 'video/mp4'}


def write_json(path, value):
    with path.open('w', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def markdown_cell(value):
    return html.escape(value).replace('|', '&#124;').replace('[', '&#91;').replace(']', '&#93;')


def write_links(out_dir, pairs):
    lines = [f'# {len(pairs)} 首精选儿歌的播放链接', '',
             '| 歌名 | 分类 | 音频 | 视频 |', '| --- | --- | --- | --- |']
    with (out_dir / 'links.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['work_id', 'title', 'category', 'audio_url', 'video_url'])
        for pair in pairs:
            audio = pair['audio']['playback_url']
            video = pair['video']['playback_url']
            title, category = pair['title'], pair['category']
            writer.writerow([pair['work_id'], title, category, audio, video])
            lines.append(f'| {markdown_cell(title)} | {markdown_cell(category)} | [音频]({audio}) | [视频]({video}) |')
    (out_dir / 'links.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')


def write_feeds(out_dir, selected_works, base_url='', release_redirects=False):
    out_dir = Path(out_dir)
    works = list(selected_works)
    header = {'schema_version': 1, 'count': len(works)}
    if base_url:
        header['base_url'] = base_url
    else:
        header['url_resolution'] = 'Resolve playback_url relative to this JSON file.'
    source = {'schema_version': 1, 'repository': 'BrclioData/brclio-sss-singles-431', 'count': len(works)}
    total = sum(w[k]['bytes'] for w in works for k in ('audio', 'video'))
    write_json(out_dir / 'catalog.json', {**source, 'total_bytes': total, 'works': works})
    pairs = []
    by_kind = {'audio': [], 'video': []}
    for work in works:
        identity = {key: work[key] for key in ('work_id', 'title', 'category')}
        pair = identity.copy()
        for kind, items in by_kind.items():
            media = work[kind]
            endpoint = urljoin(base_url, media['path'])
            entry = {
                'playback_url': endpoint, 'path': media['path'],
                'player_url': urljoin(base_url, f'./?song={work["work_id"]}&play={kind}'),
                'format': media['format'], 'mime_type': MIME_TYPES[media['format']],
                'bytes': media['bytes'], 'sha256': media['sha256'],
                'delivery': 'github_release_redirect' if release_redirects and media['storage'] == 'github_release' else 'static_file',
            }
            items.append({**identity, **entry})
            pair[kind] = entry
        pairs.append(pair)
    write_json(out_dir / 'tracks.json', {**header, 'works': pairs})
    for kind, items in by_kind.items():
        write_json(out_dir / f'singles-{kind}.json', {**header, 'media_type': kind, 'items': items})
        sources = [{**{key: w[key] for key in ('work_id', 'title', 'category', 'baseline_vercel_selected')},
                    **w[kind]} for w in works]
        write_json(out_dir / f'{kind}-sources.json', {**source, 'kind': kind,
                   'total_bytes': sum(s['bytes'] for s in sources), 'items': sources})
    write_links(out_dir, pairs)
