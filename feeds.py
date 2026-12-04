"""Create portable player feeds in a static site build directory."""

import json
from pathlib import Path


def write_json(path, value):
    with path.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def write_feeds(out_dir, selected_works):
    """Write feeds for exactly those originals included in this build."""
    out_dir = Path(out_dir)
    works = list(selected_works)
    header = {"schema_version": 1, "count": len(works)}
    write_json(out_dir / "catalog.json", {**header, "works": works})

    pairs = []
    by_kind = {"audio": [], "video": []}
    mime_types = {"webm": "audio/webm", "m4a": "audio/mp4", "mp4": "video/mp4"}
    for work in works:
        identity = {key: work[key] for key in ("work_id", "title", "category")}
        pair = identity.copy()
        for kind, items in by_kind.items():
            file = work[kind]
            original = {
                "playback_url": file["path"],
                "format": file["format"],
                "mime_type": mime_types[file["format"]],
                "bytes": file["bytes"],
                "sha256": file["sha256"],
            }
            items.append({**identity, **original})
            pair[kind] = original
        pairs.append(pair)

    header["url_resolution"] = "Resolve playback_url relative to this JSON file."
    write_json(out_dir / "tracks.json", {**header, "works": pairs})
    for kind, items in by_kind.items():
        write_json(out_dir / f"singles-{kind}.json", {**header, "media_type": kind, "items": items})
