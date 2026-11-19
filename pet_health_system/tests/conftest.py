"""测试夹具：每次跑测试用一个全新的 SQLite 库，不碰 MySQL 里的真实数据"""
import os
import sys
import tempfile

import pytest
from fastapi.testclient import TestClient

# 必须在 import app 之前设好，config 是导入时读的环境变量
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(_tmp, 'test.db')}"
os.environ["JWT_SECRET"] = "test_secret"

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import Base, engine, SessionLocal  # noqa: E402
from app.models.user import User  # noqa: E402
from app.utils.security import hash_pwd  # noqa: E402
import main  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    db.add_all(
        [
            User(username="admin", password=hash_pwd("admin123"), real_name="管理员", role="admin"),
            User(username="doc1", password=hash_pwd("123456"), real_name="张医生", role="doctor"),
            User(username="doc2", password=hash_pwd("123456"), real_name="李医生", role="doctor"),
            User(username="own1", password=hash_pwd("123456"), real_name="王小明", role="owner"),
            User(username="own2", password=hash_pwd("123456"), real_name="陈晓雨", role="owner"),
        ]
    )
    db.commit()
    db.close()
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="session")
def client():
    # 测试不启动定时任务，startup 事件在这里手动跳过
    with TestClient(main.app) as c:
        yield c


def _login(client, username, password):
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}


@pytest.fixture(scope="session")
def admin(client):
    return _login(client, "admin", "admin123")


@pytest.fixture(scope="session")
def doctor(client):
    return _login(client, "doc1", "123456")


@pytest.fixture(scope="session")
def doctor2(client):
    return _login(client, "doc2", "123456")


@pytest.fixture(scope="session")
def owner(client):
    return _login(client, "own1", "123456")


@pytest.fixture(scope="session")
def owner2(client):
    return _login(client, "own2", "123456")
