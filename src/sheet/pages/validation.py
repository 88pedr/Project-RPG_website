"""Disposable test servers. Run from project root with -m src.sheet.pages.validation."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn

from .demo import create_app


def variant(folder):
    for stem in ('mushoku_default', 'ranoa_student', 'sword_guild'):
        name = stem + '.json'
        doc = json.loads((Path('data/rulesets') / name).read_bytes())
        if stem == 'mushoku_default':
            doc['attributes']['str']['name'] = 'Potência'
            doc['attributes']['luck'] = dict(name='Sorte', minimum=0, maximum=20)
            doc['resources']['focus'] = dict(doc['resources']['hp'], name='Foco')
            doc['schools']['mist'] = dict(name='Névoa')
        else:
            doc['attributes'].append(dict(id='luck', base=4))
            doc['resources'].append(dict(id='focus', current=0))
        (folder / name).write_text(json.dumps(doc))


if __name__ == '__main__':
    import sys
    alternate = '--variant' in sys.argv
    port = 18733 if alternate else 18732
    with TemporaryDirectory() as storage, TemporaryDirectory() as seeds:
        if alternate:
            variant(Path(seeds))
        app = create_app(Path(storage), port=port, seed_dir=Path(seeds) if alternate else None)
        uvicorn.run(app, host='127.0.0.1', port=port, log_level='warning')
