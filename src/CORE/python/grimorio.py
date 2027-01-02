"""Ficha do jogador autenticado, com revisão e retrato por conta."""
import base64
import json
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import FileResponse
from pydantic import Field
from db import get_db_connection
from ficha import ler_ficha
from foto import FORMATOS, LIMITE_BYTES, normalizar_foto, ler_foto
from sessao import usuario_autenticado
from sheet.schemas import Ruleset, CharacterSheet, Contract
from sheet.core import resolve_sheet

ROOT = Path(__file__).resolve().parents[3]
RULES = Ruleset.model_validate_json((ROOT/'data/rulesets/mushoku_default.json').read_bytes())
PLACES = {p['id']: {'name': p['name'].get('pt-BR') or p['id'], 'point': p.get('point')}
          for p in json.loads((ROOT/'storage/atlas/catalog/records.json').read_bytes())['places']
          if not p.get('deprecated')}
router = APIRouter(prefix='/app/grimorio', dependencies=[Depends(usuario_autenticado)])


def migrate(connection):
    with connection.cursor() as cur:
        cur.execute("""CREATE TABLE IF NOT EXISTS grimorios (
            user_id INT PRIMARY KEY, revision CHAR(32) NOT NULL,
            dados JSON NOT NULL, retrato MEDIUMTEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)) ENGINE=InnoDB""")


def asset(path):
    def serve():
        return FileResponse(ROOT/'src/sheet'/path)
    router.add_api_route('/'+path, serve, include_in_schema=False)


for path in ('pages/index.html','pages/page.js','pages/portable.js','pages/forge.css',
             'state/controller.js','components/view/index.js','components/edit/forge.js',
             'components/edit/fields.js','components/edit/drawers.js','theme/theme.css',
             'theme/ornaments/index.js'):
    asset(path)


@router.get('/places')
def places():
    return PLACES


@router.get('/rules')
def rules():
    return RULES


def initial(uid):
    old = ler_ficha(Response(), uid)
    fields = old['campos']
    keys = dict(str='forca', agi='destreza_precisao', vit='constituicao_vitalidade',
                int='inteligencia', wil='sabedoria')
    attrs, pools = [], []
    for key, rule in RULES.attributes.items():
        value = fields.get(keys.get(key), '')
        base = int(value) if value.isdecimal() and len(value)<10 else rule.minimum
        attrs.append(dict(id=key, base=base if rule.minimum<=base<=rule.maximum else rule.minimum))
    for key, rule in RULES.resources.items():
        pair = fields.get({'hp':'pv','mana':'pm'}.get(key))
        pool = dict(id=key, current=0)
        if pair and rule.minimum<=pair['maximo']<=rule.maximum and 0<=pair['atual']<=pair['maximo'] and pair['maximo']:
            pool.update(current=pair['atual'],manual_override=pair['maximo'])
        pools.append(pool)
    return CharacterSheet(schema_version=1,id='me',ruleset_id=RULES.id,ruleset_version=RULES.version,
        name=old['nome_personagem'] or 'Personagem', rank_id=RULES.rank_order[0],
        race=fields['raca'][:120] or None, attributes=attrs,resources=pools,
        portrait={'asset_id':'legacy'} if old['tem_foto'] else None,
        masteries=[],language_ids=[],abilities=[],equipment=[],traits=[],locations=[],
        biography_md='\n'.join(f'{k}: {v}' for k,v in fields.items() if v and v!='sem_rank'))


def snapshot(sheet, revision=None):
    try:
        return dict(sheet=sheet, revision=revision, resolved=resolve_sheet(sheet,RULES,set(PLACES)))
    except ValueError as exc:
        raise HTTPException(422,str(exc)) from exc


@router.post('/api/import')
@router.post('/api/resolve')
def preview(sheet: CharacterSheet):
    return snapshot(sheet.model_copy(update={'id':'me'}))


@router.get('/api/sheets/me')
def load(uid: int=Depends(usuario_autenticado)):
    with get_db_connection() as db, db.cursor() as cur:
        cur.execute('SELECT dados,revision FROM grimorios WHERE user_id=%s',(uid,))
        row = cur.fetchone()
    return snapshot(CharacterSheet.model_validate_json(row[0]),row[1]) if row else snapshot(initial(uid),f'new-{uid}')


@router.get('/api/sheets/me/export')
def export(uid: int=Depends(usuario_autenticado)):
    return load(uid)['sheet']


@router.get('/portrait')
def portrait(uid: int=Depends(usuario_autenticado)):
    with get_db_connection() as db, db.cursor() as cur:
        cur.execute('SELECT retrato FROM grimorios WHERE user_id=%s',(uid,))
        row = cur.fetchone()
    if row:
        return row[0]
    return 'data:image/jpeg;base64,'+base64.b64encode(ler_foto(uid).body).decode()


class Save(Contract):
    sheet: CharacterSheet
    expected_revision: str | None
    image: str | None = Field(default=None,max_length=3000000)


@router.put('/api/sheets/me')
def save(body: Save, uid: int=Depends(usuario_autenticado)):
    sheet = body.sheet
    if sheet.id!='me' or not sheet.name.strip() or len(sheet.name)>80 or '@' in sheet.name or not sheet.name.isprintable():
        raise HTTPException(422,'Nome ou ficha inválida')
    rev = uuid4().hex
    result = snapshot(sheet,rev)
    image = body.image if sheet.portrait else None
    if image and image.startswith('data:'):
        prefix, _, content = image.partition(',')
        fmt = FORMATOS.get(prefix[5:].removesuffix(';base64'))
        try:
            raw = base64.b64decode(content,validate=True)
        except ValueError:
            raise HTTPException(422,'Imagem inválida')
        if not fmt or len(raw)>LIMITE_BYTES:
            raise HTTPException(422,'Imagem inválida ou acima de 2 MiB')
        normalizar_foto(raw,fmt)
    elif image and not (image.startswith('https://') and len(image)<=2048):
        raise HTTPException(422,'URL inválida')
    with get_db_connection() as db, db.cursor() as cur:
        cur.execute('SELECT id FROM users WHERE id=%s FOR UPDATE',(uid,))
        cur.fetchone()
        cur.execute('SELECT revision FROM grimorios WHERE user_id=%s FOR UPDATE',(uid,))
        row = cur.fetchone()
        if (row[0] if row else f'new-{uid}')!=body.expected_revision:
            raise HTTPException(409,'Ficha atualizada em outra aba')
        cur.execute("""INSERT INTO grimorios(user_id,revision,dados,retrato) VALUES(%s,%s,%s,%s)
            ON DUPLICATE KEY UPDATE revision=VALUES(revision),dados=VALUES(dados),retrato=VALUES(retrato)""",
            (uid,rev,sheet.model_dump_json(),image))
        cur.execute('UPDATE users SET nome_personagem=%s WHERE id=%s',(sheet.name.strip(),uid))
        db.commit()
    return result
