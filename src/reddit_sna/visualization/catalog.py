"""Local period catalog: load one hash-bound archive at a time."""
import json
import re
from pathlib import Path

from .bundle import safe_path, sha
from reddit_sna.contracts import next_month


def read_catalog(path):
    path = Path(path).resolve()
    data = json.loads(path.read_text(encoding='utf-8'))
    if data.get('schema_version') != 1 or not data.get('entries') or len(data['entries']) > 64:
        raise ValueError('Invalid explorer catalog')
    seen = set()
    for entry in data['entries']:
        if (entry['id'] in seen or not re.fullmatch('[a-z0-9-]+',entry['id'])
                or not re.fullmatch('[0-9a-f]{64}',entry['sha256'])
                or type(entry['bytes']) is not int or entry['bytes'] <= 0
                or not entry['months'] or any(next_month(a)!=b for a,b in zip(entry['months'],entry['months'][1:]))):
            raise ValueError('Duplicate or invalid catalog entry')
        seen.add(entry['id'])
        safe_path(path.parent, entry['archive'])
    return data['entries']


def verified_catalog_path(catalog, entry):
    path = safe_path(Path(catalog).resolve().parent, entry['archive'])
    if sha(path) != entry['sha256']:
        raise ValueError('Catalog archive checksum differs')
    return path
