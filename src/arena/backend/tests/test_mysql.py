"""Opt-in MySQL integration. Temporary tables shadow any persistent tables."""

import os
import subprocess
from pathlib import Path
import pytest


@pytest.mark.skipif(
    os.getenv("ARENA_MYSQL_TEST") != "1", reason="requires active local site"
)
def test_mysql():
    code = Path("src/arena/backend/storage.py").read_text()
    code += """
from contextlib import nullcontext
from db import get_db_connection
class Session:
    def cursor(self):
        return connection.cursor()
    def commit(self):
        connection.commit()
with get_db_connection() as connection:
    store=MySQL(lambda:nullcontext(Session()))
    with connection.cursor() as c:
        c.execute('CREATE TEMPORARY TABLE arena_rooms(id VARBINARY(80) PRIMARY KEY, serial BIGINT, state JSON)')
        c.execute('CREATE TEMPORARY TABLE arena_maps(room VARBINARY(80),id VARBINARY(80),original MEDIUMBLOB,PRIMARY KEY(room,id))')
    assert store.write('a',None,{'serial':0,'undo':[]})
    assert store.write('a',0,{'serial':1,'undo':[1]})
    assert not store.write('a',0,{'serial':2})
    assert store.read('a')=={'serial':1,'undo':[1]}
    store.upload('a','m',b'png')
    assert store.image('a','m')==b'png'
"""
    subprocess.run(
        ["docker", "compose", "exec", "-T", "site", "python", "-B", "-"],
        input=code,
        text=True,
        check=True,
    )
