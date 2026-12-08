"""checkli build: the model as a static website, for GitHub Pages or any web server.

It writes the read API as files (api/v1/*.json), the UI that reads them (index.html,
app.js, lib.js, style.css), the whole model in one file for programs (checkli.json), and
.nojekyll. `checkli serve` shows the same UI with the API answered live (service.py)."""
import json
import os
import shutil

from . import __version__
from .api import API

UI = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ui')
UI_FILES = ['index.html', 'app.js', 'lib.js', 'style.css']


def dumps(data):
    return json.dumps(data, ensure_ascii=False, separators=(',', ':'))


def build(p, out):
    """-> the files written, relative to out"""
    api = API(p, 'static')
    os.makedirs(out, exist_ok=True)
    written = []
    for rel, data in api.files().items():
        path = os.path.join(out, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(dumps(data))
        written.append(rel)
    for name in UI_FILES:
        shutil.copyfile(os.path.join(UI, name), os.path.join(out, name))
        written.append(name)
    whole = {'ran': api.ran, 'version': __version__, 'packs': p.model.pack_names,
             'changes': [c.as_dict() for c in p.changes.values()],
             'records': [{k: v for k, v in r.items() if k != '_line'} for r in p.records],
             'model': {k.folder: [api.entity_json(e) for e in p.model.all(k.name)] for k in p.model.registry.ordered()
                       if p.model.by_kind[k.name]},
             'problems': [x.as_dict() for x in api.problems]}
    with open(os.path.join(out, 'checkli.json'), 'w', encoding='utf-8') as f:
        json.dump(whole, f, ensure_ascii=False, indent=1)
    with open(os.path.join(out, '.nojekyll'), 'w') as f:
        f.write('')
    return sorted(written + ['checkli.json', '.nojekyll'])


def server(root, host='127.0.0.1', port=8000, **kw):
    from .service import make_server
    return make_server(root, host, port, **kw)


def serve(root, host='127.0.0.1', port=8000, **kw):
    from .service import run
    run(root, host, port, **kw)
