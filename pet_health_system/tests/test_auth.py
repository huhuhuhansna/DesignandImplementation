"""登录、鉴权和角色隔离"""


def test_login_ok(client):
    r = client.post("/api/auth/login", json={"username": "own1", "password": "123456"})
    assert r.status_code == 200
    body = r.json()
    assert body["token"]
    assert body["user"]["role"] == "owner"


def test_login_wrong_password(client):
    r = client.post("/api/auth/login", json={"username": "own1", "password": "bad"})
    assert r.status_code == 400


def test_login_no_user(client):
    r = client.post("/api/auth/login", json={"username": "ghost", "password": "123456"})
    assert r.status_code == 400


def test_need_token(client):
    assert client.get("/api/pet").status_code == 401
    assert client.get("/api/pet", headers={"Authorization": "Bearer bad"}).status_code == 401


def test_me(client, owner):
    r = client.get("/api/auth/me", headers=owner)
    assert r.status_code == 200
    assert r.json()["username"] == "own1"


def test_register_and_dup(client):
    r = client.post(
        "/api/auth/register",
        json={"username": "newbie", "password": "123456", "real_name": "新人"},
    )
    assert r.status_code == 200
    r = client.post("/api/auth/register", json={"username": "newbie", "password": "123456"})
    assert r.status_code == 400


def test_register_rejects_short_password(client):
    r = client.post("/api/auth/register", json={"username": "shortpw", "password": "123"})
    assert r.status_code == 422


def test_change_password(client, owner2):
    r = client.put(
        "/api/auth/password",
        json={"old_password": "123456", "new_password": "654321"},
        headers=owner2,
    )
    assert r.status_code == 200
    assert client.post(
        "/api/auth/login", json={"username": "own2", "password": "654321"}
    ).status_code == 200
    # 改回来，别影响其他用例
    client.put(
        "/api/auth/password",
        json={"old_password": "654321", "new_password": "123456"},
        headers=owner2,
    )


def test_change_password_wrong_old(client, owner):
    r = client.put(
        "/api/auth/password",
        json={"old_password": "wrong", "new_password": "abcdef"},
        headers=owner,
    )
    assert r.status_code == 400


def test_owner_cannot_manage_users(client, owner):
    assert client.get("/api/auth/users", headers=owner).status_code == 403


def test_admin_manage_users(client, admin):
    r = client.post(
        "/api/auth/users",
        json={"username": "doc3", "password": "123456", "role": "doctor"},
        headers=admin,
    )
    assert r.status_code == 200

    r = client.get("/api/auth/users", params={"role": "doctor"}, headers=admin)
    assert r.status_code == 200
    names = [u["username"] for u in r.json()]
    assert "doc3" in names

    uid = [u["id"] for u in r.json() if u["username"] == "doc3"][0]
    assert client.put(f"/api/auth/users/{uid}", json={"enable": 0}, headers=admin).status_code == 200
    # 禁用后不能登录
    assert client.post(
        "/api/auth/login", json={"username": "doc3", "password": "123456"}
    ).status_code == 403
    assert client.delete(f"/api/auth/users/{uid}", headers=admin).status_code == 200


def test_admin_cannot_disable_self(client, admin):
    me = client.get("/api/auth/me", headers=admin).json()
    r = client.put(f"/api/auth/users/{me['id']}", json={"enable": 0}, headers=admin)
    assert r.status_code == 400


def test_admin_cannot_delete_linked_users(client, admin, owner):
    doctor = client.post(
        "/api/auth/users", json={"username": "doclink", "password": "123456", "role": "doctor"}, headers=admin
    ).json()["id"]
    pid = client.post("/api/pet", json={"name": "已有诊疗关系", "doctor_id": doctor}, headers=owner).json()["id"]
    owner_id = client.get("/api/auth/me", headers=owner).json()["id"]
    for uid in (owner_id, doctor):
        response = client.delete(f"/api/auth/users/{uid}", headers=admin)
        assert response.status_code == 409
        assert "停用" in response.json()["detail"]
    pet = client.get(f"/api/pet/{pid}", headers=owner).json()
    assert pet["doctor_id"] == doctor


def test_doctors_list(client, owner):
    r = client.get("/api/auth/doctors", headers=owner)
    assert r.status_code == 200
    assert len(r.json()) >= 2
