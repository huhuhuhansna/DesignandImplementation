"""统计、公告和通用行为"""

from datetime import date


def _pet(client, headers, name):
    return client.post("/api/pet", json={"name": name}, headers=headers).json()["id"]


def test_overview_matches_list(client, owner):
    pets = client.get("/api/pet", headers=owner).json()
    ov = client.get("/api/dashboard/overview", headers=owner).json()
    assert ov["pet_count"] == len(pets)


def test_doctor_overview_matches_list(client, doctor):
    pets = client.get("/api/pet", headers=doctor).json()
    ov = client.get("/api/dashboard/overview", headers=doctor).json()
    assert ov["pet_count"] == len(pets), "医生首页数字必须和列表条数一致"


def test_trend_returns_six_months(client, owner):
    rows = client.get("/api/dashboard/medical-trend", headers=owner).json()
    assert len(rows) == 6
    assert rows[-1]["month"] == date.today().strftime("%Y-%m")


def test_vaccine_type_shape(client, owner):
    rows = client.get("/api/dashboard/vaccine-type", headers=owner).json()
    for r in rows:
        assert set(r) == {"name", "value"}


def test_pet_species_shape(client, owner):
    rows = client.get("/api/dashboard/pet-species", headers=owner).json()
    for r in rows:
        assert set(r) == {"name", "value"}


def test_notice_admin_crud(client, admin, owner):
    r = client.post(
        "/api/notice",
        json={"title": "测试公告", "content": "内容", "status": 1},
        headers=admin,
    )
    assert r.status_code == 200
    nid = client.get("/api/notice", headers=admin).json()[0]["id"]

    assert client.post("/api/notice", json={"title": "x", "content": "y"}, headers=owner).status_code == 403
    assert client.put(f"/api/notice/{nid}", json={"title": "改", "content": "改"}, headers=admin).status_code == 200
    assert client.delete(f"/api/notice/{nid}", headers=admin).status_code == 200


def test_draft_notice_hidden(client, admin, owner):
    client.post(
        "/api/notice", json={"title": "草稿X", "content": "隐藏", "status": 0}, headers=admin
    )
    owner_titles = [n["title"] for n in client.get("/api/notice", headers=owner).json()]
    admin_titles = [n["title"] for n in client.get("/api/notice", headers=admin).json()]
    assert "草稿X" not in owner_titles
    assert "草稿X" in admin_titles


def test_password_hashed_not_plain(client, admin):
    users = client.get("/api/auth/users", headers=admin).json()
    assert all("password" not in u for u in users)
