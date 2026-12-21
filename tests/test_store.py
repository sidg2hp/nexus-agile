import pytest
from fastapi import HTTPException

from nexus.store import engine, read, save, schema, token


def test_concurrent_reset():
    schema.create_all(engine)
    with engine.begin() as db:
        a, b = token(), token()
        r = save(db, a, {"old": True})
        save(db, b, {})
        save(db, a, {}, r)
        assert read(db, b).state == {}
        with pytest.raises(HTTPException):
            save(db, a, {}, r)
