import json


class MySQL:
    """A single conditional UPDATE commits the entire room and its undo log."""

    def __init__(self, connect):
        self.connect = connect

    def install(self):
        with self.connect() as db, db.cursor() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS arena_rooms (
                id VARBINARY(80) PRIMARY KEY, serial BIGINT NOT NULL, state JSON NOT NULL) ENGINE=InnoDB""")
            c.execute("""CREATE TABLE IF NOT EXISTS arena_maps (
                room VARBINARY(80), id VARBINARY(80), original MEDIUMBLOB NOT NULL,
                PRIMARY KEY(room,id), FOREIGN KEY(room) REFERENCES arena_rooms(id)) ENGINE=InnoDB""")

    def read(self, key):
        with self.connect() as db, db.cursor() as c:
            c.execute("SELECT state FROM arena_rooms WHERE id=%s", (key,))
            row = c.fetchone()
            if row is None:
                raise KeyError(key)
            return json.loads(row[0])

    def write(self, key, rev, data):
        raw = json.dumps(data, allow_nan=False)
        with self.connect() as db, db.cursor() as c:
            if rev is None:
                c.execute(
                    "INSERT INTO arena_rooms VALUES(%s,%s,%s)",
                    (key, data["serial"], raw),
                )
            else:
                c.execute(
                    "UPDATE arena_rooms SET serial=%s,state=%s WHERE id=%s AND serial=%s",
                    (data["serial"], raw, key, rev),
                )
            success = c.rowcount == 1
            db.commit()
            return success

    def upload(self, key, mid, raw):
        with self.connect() as db, db.cursor() as c:
            c.execute("INSERT INTO arena_maps VALUES(%s,%s,%s)", (key, mid, raw))
            db.commit()

    def image(self, key, mid):
        with self.connect() as db, db.cursor() as c:
            c.execute(
                "SELECT original FROM arena_maps WHERE room=%s AND id=%s", (key, mid)
            )
            row = c.fetchone()
            if row is None:
                raise KeyError(mid)
            return bytes(row[0])
