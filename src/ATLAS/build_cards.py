"""Project public fields from BE-02 for the four non-geographic catalog groups."""
import json
from pathlib import Path
from collections import defaultdict

root = Path(__file__).resolve().parent
catalog = root.parents[1] / 'storage/atlas/catalog'
records = json.loads((catalog / 'records.json').read_text())
places = json.loads((catalog / 'index.json').read_text())['places']
chapters = {c['id']: c for c in records['chapters']}
moments = {c['moment']: c for c in chapters.values()}
volumes = defaultdict(set)
for position in records['positions']:
    if position.get('revealed') in chapters:
        volumes[position['character']].add(chapters[position['revealed']]['volume'])

cards = []
for group, label in [('characters','Personagem'), ('territories','Território'),
                     ('chapters','Capítulo'), ('moments','Momento')]:
    for row in records[group]:
        key = row['id']
        names = row.get('name') or row.get('title') or moments.get(key, {}).get('title', {})
        title = names.get('pt-BR') or key
        if group == 'moments':
            title = f"Momento {row['order']} · {title}"
        refs = {row['volume']} if 'volume' in row else set()
        if group == 'characters':
            refs = volumes[key]
        regions = {places[p]['continent_id'] for p in row.get('places', []) if p in places}
        cards.append(dict(id=f"{group}:{key}", category=label, name=title,
                          aliases=list(dict.fromkeys([key, *names.values()])),
                          continent_id=next(iter(regions)) if len(regions)==1 else '',
                          lore=row.get('description', {}).get('pt-BR', ''),
                          volume_refs=sorted(refs)))
(root / 'web/cards.json').write_text(json.dumps(cards, ensure_ascii=False, indent=1)+'\n')

territories = [dict(name=t['name']['pt-BR'], color=t['color'], polygon=t['polygon'])
               for t in records['territories']]
(root / 'web/territories.json').write_text(json.dumps(territories, ensure_ascii=False)+'\n')
