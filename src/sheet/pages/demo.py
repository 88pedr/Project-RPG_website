"""Run with python -m src.sheet.pages.demo PRIVATE_DIRECTORY."""
import json
import sys
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.responses import RedirectResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from ..core.http import create_router
from ..core.persistence import SheetStore
from ..schemas import Ruleset


def create_app(directory, *, port=18731, seed_dir=None):
    module = Path(__file__).resolve().parents[1]
    root = module.parents[1]
    rules = (seed_dir or root / 'data/rulesets') / 'mushoku_default.json'
    places = json.loads((root / 'storage/atlas/catalog/records.json').read_bytes())['places']
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=['127.0.0.1'])
    if directory.resolve().is_relative_to(rules.parent):
        raise ValueError('Não grave nas sementes')

    def serve(path):
        def response():
            return FileResponse(path, headers={'Cache-Control': 'no-store'})
        return response

    for asset in (
        'pages/index.html', 'pages/page.js', 'pages/forge.css', 'pages/portable.js',
        'state/controller.js', 'components/view/index.js', 'components/edit/forge.js',
        'components/edit/drawers.js', 'components/edit/fields.js',
        'theme/theme.css', 'theme/ornaments/index.js',
    ):
        app.add_api_route('/' + asset, serve(module / asset))
    app.add_api_route('/pages/', serve(module / 'pages/index.html'), methods=['GET', 'HEAD'])
    app.add_api_route('/demo/world.webp', serve(module.parent / 'ATLAS/web/world-map.webp'))

    @app.get('/')
    def home():
        return RedirectResponse('/pages/')

    @app.get('/demo/places')
    def locations():
        return {p['id']: {'name': p['name'].get('pt-BR') or p['id'], 'point': p.get('point')}
                for p in places}

    store = SheetStore(directory, rules.parent, Ruleset.model_validate_json(rules.read_bytes()),
                       {p['id'] for p in places})
    app.include_router(create_router(store, f'http://127.0.0.1:{port}'))

    @app.get('/data/rulesets/mushoku_default.json')
    def config():
        return FileResponse(rules)

    return app


if __name__ == '__main__':
    uvicorn.run(create_app(Path(sys.argv[1])), host='127.0.0.1', port=18731)
