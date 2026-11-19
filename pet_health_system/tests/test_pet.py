"""宠物档案、数据隔离、照片上传"""


def _make_pet(client, headers, name="咪咪"):
    r = client.post(
        "/api/pet",
        json={"name": name, "species": "猫", "breed": "田园猫", "sex": "母", "weight": 4.2},
        headers=headers,
    )
    assert r.status_code == 200, r.text
    return r.json()["id"]


def test_add_and_get_pet(client, owner):
    pid = _make_pet(client, owner)
    r = client.get(f"/api/pet/{pid}", headers=owner)
    assert r.status_code == 200
    assert r.json()["name"] == "咪咪"
    assert r.json()["owner_name"] == "王小明"


def test_pet_name_required(client, owner):
    r = client.post("/api/pet", json={"name": ""}, headers=owner)
    assert r.status_code == 422


def test_owner_only_sees_own_pets(client, owner, owner2):
    _make_pet(client, owner2, "别人的猫")
    names = [p["name"] for p in client.get("/api/pet", headers=owner).json()]
    assert "别人的猫" not in names

    names2 = [p["name"] for p in client.get("/api/pet", headers=owner2).json()]
    assert "别人的猫" in names2


def test_owner_cannot_read_other_pet(client, owner, owner2):
    pid = _make_pet(client, owner2, "私有猫")
    assert client.get(f"/api/pet/{pid}", headers=owner).status_code == 403
    assert client.put(f"/api/pet/{pid}", json={"name": "改名"}, headers=owner).status_code == 403
    assert client.delete(f"/api/pet/{pid}", headers=owner).status_code == 403


def test_doctor_cannot_create_pet(client, doctor):
    r = client.post("/api/pet", json={"name": "医生建的"}, headers=doctor)
    assert r.status_code == 403


def test_doctor_sees_unassigned_pet(client, doctor):
    # 没有指定医生时医生可以接诊，列表里应该能看到
    pid = client.post(
        "/api/pet", json={"name": "待接诊"}, headers=client.post(
            "/api/auth/login", json={"username": "own1", "password": "123456"}
        ).json() and {"Authorization": "Bearer " + client.post(
            "/api/auth/login", json={"username": "own1", "password": "123456"}
        ).json()["token"]}
    ).json()["id"]
    names = [p["name"] for p in client.get("/api/pet", headers=doctor).json()]
    assert "待接诊" in names
    assert client.get(f"/api/pet/{pid}", headers=doctor).status_code == 200


def test_admin_sees_all(client, admin):
    names = [p["name"] for p in client.get("/api/pet", headers=admin).json()]
    assert "咪咪" in names


def test_update_pet(client, owner):
    pid = _make_pet(client, owner, "要改名的")
    r = client.put(f"/api/pet/{pid}", json={"name": "改好了", "weight": 5.5}, headers=owner)
    assert r.status_code == 200
    assert client.get(f"/api/pet/{pid}", headers=owner).json()["name"] == "改好了"


def test_delete_pet_cascades(client, owner):
    pid = _make_pet(client, owner, "要删掉的")
    client.post(
        "/api/vaccine",
        json={"pet_id": pid, "vaccine_name": "猫三联", "vaccinate_date": "2024-01-01"},
        headers=owner,
    )
    assert client.delete(f"/api/pet/{pid}", headers=owner).status_code == 200
    assert client.get(f"/api/pet/{pid}", headers=owner).status_code == 404
    # 宠物没了，提醒和疫苗都不该留下
    reminders = client.get("/api/reminder", headers=owner).json()
    assert all(r["pet_id"] != pid for r in reminders)


def test_upload_photo_rejects_bad_ext(client, owner):
    pid = _make_pet(client, owner, "照片猫")
    r = client.post(
        f"/api/pet/{pid}/photo",
        files={"file": ("a.txt", b"hello", "text/plain")},
        headers=owner,
    )
    assert r.status_code == 400


def test_upload_photo_rejects_fake_image(client, owner):
    pid = _make_pet(client, owner, "假图猫")
    r = client.post(
        f"/api/pet/{pid}/photo",
        files={"file": ("a.png", b"not an image", "image/png")},
        headers=owner,
    )
    assert r.status_code == 400
    assert "不是有效图片" in r.json()["detail"]


def test_upload_photo_ok(client, owner):
    pid = _make_pet(client, owner, "真图猫")
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 64
    r = client.post(
        f"/api/pet/{pid}/photo",
        files={"file": ("a.png", png, "image/png")},
        headers=owner,
    )
    assert r.status_code == 200, r.text
    assert r.json()["photo"].startswith("/static/photos/")
