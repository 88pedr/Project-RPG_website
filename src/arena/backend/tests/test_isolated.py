"""Run against a fresh local mysqld with no TCP listener."""

import os
import subprocess
import tempfile
import time
from threading import Barrier
from concurrent.futures import ThreadPoolExecutor

import pytest
from ..storage import MySQL
from .test_exploration import setup, hub, read


@pytest.fixture(scope="module")
def database():
    if os.getenv("ARENA_ISOLATED") != "1":
        pytest.skip("set ARENA_ISOLATED=1 for disposable local MySQL")
    import mysql.connector

    with tempfile.TemporaryDirectory() as folder:
        socket = folder + "/mysql.sock"
        args = [
            "/usr/sbin/mysqld",
            "--no-defaults",
            "--datadir=" + folder + "/data",
            "--socket=" + socket,
            "--pid-file=" + folder + "/mysql.pid",
            "--secure-file-priv=NULL",
            "--mysqlx=OFF",
            "--skip-networking",
        ]
        subprocess.run(args + ["--initialize-insecure"], check=True, cwd=folder)
        server = subprocess.Popen(args, cwd=folder)

        def connect(db="qa"):
            return mysql.connector.connect(
                unix_socket=socket, user="root", database=db, use_pure=True
            )

        try:
            for _ in range(100):
                if server.poll() is not None:
                    pytest.fail("mysqld exited")
                try:
                    with connect(None) as db, db.cursor() as cur:
                        cur.execute("CREATE DATABASE qa")
                    break
                except mysql.connector.Error:
                    time.sleep(0.1)
            else:
                pytest.fail("mysqld timeout")
            MySQL(connect).install()
            yield connect
        finally:
            if server.poll() is None:
                server.terminate()
                server.wait(timeout=30)


def test_parallel_writers(database):
    store = MySQL(database)
    store.write("race", None, setup().row)
    barrier = Barrier(4, timeout=10)

    def writer(i):
        row = store.read("race")
        row.update(serial=1, winner=i)

        def concurrent():
            db = database()
            ids[i] = db.connection_id
            barrier.wait()
            return db

        return MySQL(concurrent).write("race", 0, row)

    ids = {}
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(writer, range(4)))
    print("MySQL sessions", ids, "CAS", results)
    assert len(set(ids.values())) == 4
    assert results.count(True) == 1
    assert store.read("race")["winner"] == results.index(True)


def test_restart(database):
    store = MySQL(database)
    for key in ("e", "another"):
        store.write(key, None, setup().row)
    first = read(hub(store), 2)["explored"]
    row = store.read("e")
    row["state"]["tokens"][0]["center"]["x"] = 250
    row["serial"] += 1
    assert store.write("e", row["serial"] - 1, row)
    h = hub(MySQL(database))
    second = read(h, 2)["explored"]
    assert first and len(second) > len(first)
    assert all(poly in second for poly in first)
    assert read(hub(MySQL(database)), 2)["explored"] == second
    assert not any(poly in second for poly in read(h, 3)["explored"])
    assert (
        "exploration" not in store.read("another")
        or not store.read("another")["exploration"]
    )
