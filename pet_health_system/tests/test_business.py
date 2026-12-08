"""疫苗、病历、提醒联动和定时任务"""

from datetime import date, timedelta

from app.database import SessionLocal
from app.models.medical_record import MedicalRecord
from app.models.reminder import Reminder
from app.services.task_scheduler import scan_vaccine_expire


def _pet(client, headers, name="测试宠物"):
    r = client.post("/api/pet", json={"name": name, "species": "狗"}, headers=headers)
    return r.json()["id"]


def _iso(d: date) -> str:
    return d.isoformat()


def test_vaccine_add_and_list(client, owner):
    pid = _pet(client, owner, "疫苗狗")
    r = client.post(
        "/api/vaccine",
        json={"pet_id": pid, "vaccine_name": "犬六联", "vaccinate_date": "2024-03-01", "next_date": ""},
        headers=owner,
    )
    assert r.status_code == 200
    rows = client.get(f"/api/vaccine/pet/{pid}", headers=owner).json()
    assert len(rows) == 1
    assert rows[0]["vaccine_name"] == "犬六联"
    assert rows[0]["next_date"] is None


def test_vaccine_rejects_next_before_vaccinate(client, owner):
    pid = _pet(client, owner, "日期狗")
    r = client.post(
        "/api/vaccine",
        json={
            "pet_id": pid,
            "vaccine_name": "狂犬",
            "vaccinate_date": "2024-06-01",
            "next_date": "2024-05-01",
        },
        headers=owner,
    )
    assert r.status_code == 422
    assert "下次接种日期不能早于接种日期" in r.text


def test_vaccine_creates_reminder(client, owner):
    pid = _pet(client, owner, "提醒狗")
    next_day = date.today() + timedelta(days=10)
    client.post(
        "/api/vaccine",
        json={
            "pet_id": pid,
            "vaccine_name": "犬四联",
            "vaccinate_date": _iso(date.today()),
            "next_date": _iso(next_day),
        },
        headers=owner,
    )
    rows = client.get("/api/reminder", headers=owner).json()
    mine = [r for r in rows if r["pet_id"] == pid and r["source"] == "manual"]
    assert len(mine) == 1
    assert mine[0]["source_id"] is not None
    assert mine[0]["pet_name"] == "提醒狗"


def test_vaccine_update_syncs_reminder(client, owner):
    pid = _pet(client, owner, "改期狗")
    r = client.post(
        "/api/vaccine",
        json={
            "pet_id": pid,
            "vaccine_name": "犬四联",
            "vaccinate_date": _iso(date.today()),
            "next_date": _iso(date.today() + timedelta(days=5)),
        },
        headers=owner,
    )
    rec_id = r.json()["id"]
    scan_vaccine_expire()
    before = [row for row in client.get("/api/reminder", headers=owner).json() if row["pet_id"] == pid]
    assert {row["source"] for row in before} == {"auto", "manual"}
    client.put(
        f"/api/vaccine/{rec_id}",
        json={
            "pet_id": pid,
            "vaccine_name": "犬四联",
            "vaccinate_date": _iso(date.today()),
            "next_date": _iso(date.today() + timedelta(days=30)),
        },
        headers=owner,
    )
    rows = [x for x in client.get("/api/reminder", headers=owner).json() if x["pet_id"] == pid]
    assert len(rows) == 1, "改日期不该产生第二条提醒"
    assert rows[0]["remind_date"] == _iso(date.today() + timedelta(days=27))


def test_vaccine_delete_removes_reminder(client, owner):
    pid = _pet(client, owner, "删苗狗")
    r = client.post(
        "/api/vaccine",
        json={
            "pet_id": pid,
            "vaccine_name": "狂犬",
            "vaccinate_date": _iso(date.today()),
            "next_date": _iso(date.today() + timedelta(days=20)),
        },
        headers=owner,
    )
    rec_id = r.json()["id"]
    client.delete(f"/api/vaccine/{rec_id}", headers=owner)
    rows = [x for x in client.get("/api/reminder", headers=owner).json() if x["pet_id"] == pid]
    assert rows == []


def test_owner_cannot_add_to_others_pet(client, owner, owner2):
    pid = _pet(client, owner2, "别人的狗")
    r = client.post(
        "/api/vaccine",
        json={"pet_id": pid, "vaccine_name": "犬六联", "vaccinate_date": "2024-01-01"},
        headers=owner,
    )
    assert r.status_code == 403


def test_medical_only_doctor(client, owner):
    pid = _pet(client, owner, "病历狗")
    r = client.post(
        "/api/medical",
        json={"pet_id": pid, "visit_date": "2024-05-01", "diagnosis": "感冒"},
        headers=owner,
    )
    assert r.status_code == 403


def test_medical_doctor_binds_pet(client, doctor, owner):
    pid = _pet(client, owner, "接诊狗")
    r = client.post(
        "/api/medical",
        json={"pet_id": pid, "visit_date": "2024-05-01", "diagnosis": "皮肤病"},
        headers=doctor,
    )
    assert r.status_code == 200
    # 录完病历，宠物就归这个医生了
    assert client.get(f"/api/pet/{pid}", headers=doctor).json()["doctor_name"] == "张医生"


def test_doctor_cannot_edit_others_medical(client, doctor, doctor2, owner):
    pid = _pet(client, owner, "跨医生狗")
    r = client.post(
        "/api/medical",
        json={"pet_id": pid, "visit_date": "2024-05-01", "diagnosis": "A"},
        headers=doctor,
    )
    rec_id = r.json().get("id") or client.get(f"/api/medical/pet/{pid}", headers=doctor).json()[0]["id"]
    r = client.put(
        f"/api/medical/{rec_id}",
        json={"pet_id": pid, "visit_date": "2024-05-02", "diagnosis": "B"},
        headers=doctor2,
    )
    assert r.status_code == 403


def test_medical_edit_and_delete(client, doctor, owner):
    pid = _pet(client, owner, "编辑病历狗")
    client.post(
        "/api/medical",
        json={"pet_id": pid, "visit_date": "2024-05-01", "diagnosis": "初始"},
        headers=doctor,
    )
    rec = client.get(f"/api/medical/pet/{pid}", headers=doctor).json()[0]
    assert rec["doctor_name"] == "张医生"
    with SessionLocal.begin() as db:
        db.get(MedicalRecord, rec["id"]).ai_summary = "之前的摘要"
    r = client.put(
        f"/api/medical/{rec['id']}",
        json={"pet_id": pid, "visit_date": "2024-05-03", "diagnosis": "改过"},
        headers=doctor,
    )
    assert r.status_code == 200
    changed = client.get(f"/api/medical/{rec['id']}", headers=doctor).json()
    assert changed["diagnosis"] == "改过"
    assert changed["ai_summary"] is None
    assert client.delete(f"/api/medical/{rec['id']}", headers=doctor).status_code == 200


def test_owner_cannot_edit_medical(client, doctor, owner):
    pid = _pet(client, owner, "只读病历狗")
    client.post(
        "/api/medical",
        json={"pet_id": pid, "visit_date": "2024-05-01", "diagnosis": "只读"},
        headers=doctor,
    )
    rec = client.get(f"/api/medical/pet/{pid}", headers=doctor).json()[0]
    r = client.put(
        f"/api/medical/{rec['id']}",
        json={"pet_id": pid, "visit_date": "2024-05-02"},
        headers=owner,
    )
    assert r.status_code == 403


def test_reminder_manual_create(client, owner):
    pid = _pet(client, owner, "手动提醒狗")
    r = client.post(
        "/api/reminder",
        json={
            "pet_id": pid,
            "type": "checkup",
            "title": "该体检了",
            "remind_date": _iso(date.today()),
        },
        headers=owner,
    )
    assert r.status_code == 200
    rows = client.get("/api/reminder", params={"status": 0}, headers=owner).json()
    assert any(x["title"] == "该体检了" for x in rows)


def test_reminder_bad_type(client, owner):
    pid = _pet(client, owner, "类型狗")
    r = client.post(
        "/api/reminder",
        json={"pet_id": pid, "type": "乱填", "title": "x", "remind_date": _iso(date.today())},
        headers=owner,
    )
    assert r.status_code == 400


def test_reminder_read_and_delete(client, owner):
    pid = _pet(client, owner, "已读狗")
    client.post(
        "/api/reminder",
        json={"pet_id": pid, "title": "读我", "remind_date": _iso(date.today())},
        headers=owner,
    )
    rid = [x for x in client.get("/api/reminder", headers=owner).json() if x["title"] == "读我"][0]["id"]
    assert client.put(f"/api/reminder/{rid}/read", headers=owner).status_code == 200
    assert client.delete(f"/api/reminder/{rid}", headers=owner).status_code == 200


def test_deworm_reminder_and_bulk_read_scope(client, admin, owner, owner2):
    created = []
    for headers in (owner, owner2):
        pid = _pet(client, headers, "驱虫提醒")
        response = client.post(
            "/api/reminder",
            json={"pet_id": pid, "type": "deworm", "title": "该驱虫了", "remind_date": _iso(date.today())},
            headers=headers,
        )
        assert response.status_code == 200
        created.append(response.json()["id"])

    assert client.put("/api/reminder/read-all", headers=owner).status_code == 200
    statuses = {r["id"]: r["status"] for r in client.get("/api/reminder", headers=admin).json()}
    assert [statuses[rid] for rid in created] == [1, 0]
    assert client.put("/api/reminder/read-all", headers=admin).status_code == 200
    assert client.get("/api/reminder?status=0", headers=admin).json() == []


def test_operation_log_serialization_pagination_and_pet_filter(client, admin, owner, owner2, doctor):
    pid = _pet(client, owner, "日志宠物")
    for index in range(3):
        response = client.post(
            "/api/vaccine",
            json={"pet_id": pid, "vaccine_name": f"疫苗{index}", "vaccinate_date": _iso(date.today())},
            headers=owner,
        )
        assert response.status_code == 200
    response = client.post("/api/medical", json={"pet_id": pid, "visit_date": _iso(date.today())}, headers=doctor)
    assert response.status_code == 200

    params = {"pet_id": pid, "action": "vaccine_create", "page_size": 2, "include_total": True}
    page1 = client.get("/api/logs/operations", headers=admin, params=params).json()
    page2 = client.get("/api/logs/operations", headers=owner, params={**params, "page": 2}).json()
    assert page1["total"] == page2["total"] == 3
    assert len(page1["items"]) == 2 and len(page2["items"]) == 1
    assert page2["items"][0]["details"]["vaccine_name"] == "疫苗0"
    assert client.get("/api/logs/operations", headers=owner2, params=params).json() == {"items": [], "total": 0}
    medical_logs = client.get(
        "/api/logs/operations", headers=admin, params={"pet_id": pid, "action": "medical_create"}
    ).json()
    assert len(medical_logs) == 1 and medical_logs[0]["resource_id"] == response.json()["id"]


def test_scan_creates_once_and_handles_expired(client, owner):
    pid = _pet(client, owner, "定时狗")
    # 一条 3 天后到期，一条已过期 10 天
    client.post(
        "/api/vaccine",
        json={
            "pet_id": pid,
            "vaccine_name": "快到期苗",
            "vaccinate_date": _iso(date.today()),
            "next_date": _iso(date.today() + timedelta(days=3)),
        },
        headers=owner,
    )
    client.post(
        "/api/vaccine",
        json={
            "pet_id": pid,
            "vaccine_name": "过期苗",
            "vaccinate_date": _iso(date.today() - timedelta(days=100)),
            "next_date": _iso(date.today() - timedelta(days=10)),
        },
        headers=owner,
    )

    scan_vaccine_expire()
    scan_vaccine_expire()  # 跑第二次不该再新增

    db = SessionLocal()
    try:
        rows = db.query(Reminder).filter(
            Reminder.pet_id == pid, Reminder.source == "auto"
        ).all()
        titles = sorted(r.title for r in rows)
        assert len(rows) == 2, titles
        assert any("已过期" in t for t in titles)
    finally:
        db.close()


def test_scan_ignores_far_future(client, owner):
    pid = _pet(client, owner, "远期狗")
    client.post(
        "/api/vaccine",
        json={
            "pet_id": pid,
            "vaccine_name": "远期苗",
            "vaccinate_date": _iso(date.today()),
            "next_date": _iso(date.today() + timedelta(days=60)),
        },
        headers=owner,
    )
    scan_vaccine_expire()
    db = SessionLocal()
    try:
        n = db.query(Reminder).filter(
            Reminder.pet_id == pid, Reminder.source == "auto"
        ).count()
        assert n == 0
    finally:
        db.close()


def test_new_vaccination_replaces_old_pending_reminders(client, owner):
    pet_id = _pet(client, owner, "加强针测试")
    today = date.today()

    def vaccinate(name, given, due):
        response = client.post("/api/vaccine", headers=owner, json={
            "pet_id": pet_id,
            "vaccine_name": name,
            "vaccinate_date": given.isoformat(),
            "next_date": due.isoformat(),
        })
        assert response.status_code == 200, response.text
        return response.json()["id"]

    old_record = vaccinate("Rabies", today - timedelta(days=60), today - timedelta(days=5))
    scan_vaccine_expire()
    current = client.get("/api/reminder?status=0", headers=owner).json()
    old = [row for row in current if row["pet_id"] == pet_id]
    assert {row["source"] for row in old} == {"manual", "auto"}
    historical_id = next(row["id"] for row in old if row["source"] == "auto")
    assert client.put(f"/api/reminder/{historical_id}/read", headers=owner).status_code == 200
    count_before = client.get("/api/reminder/today", headers=owner).json()["count"]

    latest_record = vaccinate(" RABIES ", today, today + timedelta(days=30))
    pet = client.get(f"/api/pet/{pet_id}", headers=owner).json()
    listed_pet = next(row for row in client.get("/api/pet", headers=owner).json() if row["id"] == pet_id)
    assert pet["vaccine_count"] == listed_pet["vaccine_count"] == 2
    assert pet["next_vaccine_date"] == listed_pet["next_vaccine_date"] == (today + timedelta(days=30)).isoformat()
    own_note = client.post("/api/reminder", headers=owner, json={
        "pet_id": pet_id, "type": "vaccine", "title": "自建接种备忘", "remind_date": today.isoformat(),
    })
    assert own_note.status_code == 200
    scan_vaccine_expire()

    listed = client.get("/api/reminder", headers=owner).json()
    pending = [row for row in listed if row["pet_id"] == pet_id and row["status"] == 0]
    assert {row["source_id"] for row in pending} == {latest_record, None}
    assert any(row["id"] == historical_id and row["status"] == 1 for row in listed)
    assert client.get("/api/reminder/today", headers=owner).json()["count"] == count_before
    assert client.get("/api/dashboard/overview", headers=owner).json()["unread_count"] == sum(
        row["status"] == 0 for row in listed
    )
    for_pet = client.get(f"/api/logs/reminders/{pet_id}", headers=owner).json()["reminders"]
    assert {row["id"] for row in for_pet} == {row["id"] for row in pending}

    with SessionLocal() as db:
        assert db.query(Reminder).filter(
            Reminder.pet_id == pet_id, Reminder.source == "auto", Reminder.source_id == old_record
        ).count() == 1
