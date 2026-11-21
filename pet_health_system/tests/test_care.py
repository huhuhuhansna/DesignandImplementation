from datetime import date, timedelta

import pytest

from app.api import care
from app.database import SessionLocal
from app.models.care import CareCheckin, CareTask, WeightRecord


@pytest.fixture
def today(monkeypatch):
    day = date(2026, 11, 20)
    monkeypatch.setattr(care, "care_today", lambda: day)
    return day


@pytest.fixture
def pet_id(client, owner, today):
    created = client.post(
        "/api/pet",
        headers=owner,
        json={"name": "成长测试", "weight": 4.15, "birthday": str(today - timedelta(days=30))},
    )
    assert created.status_code == 200, created.text
    return created.json()["id"]


def _assign_doctor(client, owner, doctor, pet_id):
    code = client.post("/api/consultation/code/generate", headers=owner, json={"pet_id": pet_id})
    assert code.status_code == 200, code.text
    assert code.json()["is_valid"] is True
    assigned = client.post("/api/consultation/code/use", headers=doctor, json={"code": code.json()["code"]})
    assert assigned.status_code == 200, assigned.text
    assert assigned.json()["pet_id"] == pet_id


def test_weight_history_keeps_latest_measurement(client, pet_id, owner, owner2, today):
    root = f"/api/care/{pet_id}"
    pet_url = f"/api/pet/{pet_id}"
    assert client.get(root, headers=owner).json()["weights"] == []
    assert client.get(pet_url, headers=owner).json()["weight_tracked"] is False
    assert client.get(pet_url, headers=owner).json()["weight"] == 4.15

    newest = {"measured_date": str(today), "weight": 4.25}
    earlier = {"measured_date": str(today - timedelta(days=10)), "weight": 4.10}
    assert client.post(root + "/weights", headers=owner2, json=newest).status_code == 403
    assert client.post(root + "/weights", headers=owner, json=newest).status_code == 200
    assert client.post(root + "/weights", headers=owner, json=earlier).status_code == 200
    assert client.post(root + "/weights", headers=owner, json=newest).status_code == 409
    assert client.post(root + "/weights", headers=owner, json={**newest, "weight": 0.001}).status_code == 422
    outside_lifetime = {**newest, "measured_date": str(today - timedelta(days=31))}
    future = {**newest, "measured_date": str(today + timedelta(days=1))}
    assert client.post(root + "/weights", headers=owner, json=outside_lifetime).status_code == 400
    assert client.post(root + "/weights", headers=owner, json=future).status_code == 400

    timeline = client.get(root, headers=owner).json()["weights"]
    assert [row["weight"] for row in timeline] == [4.10, 4.25]
    profile = client.get(pet_url, headers=owner).json()
    assert profile["weight_tracked"] is True
    assert profile["weight"] == 4.25

    # 旧详情表单保存其他字段时，不得覆盖成长档案的最新体重。
    changed = client.put(pet_url, headers=owner, json={**profile, "name": "新名字", "weight": 4.15})
    assert changed.status_code == 200, changed.text
    profile = client.get(pet_url, headers=owner).json()
    assert profile["name"] == "新名字"
    assert profile["weight"] == 4.25


def test_medication_and_followup_require_assignment_and_track_feedback(
    client, pet_id, owner, owner2, doctor, doctor2, today, monkeypatch
):
    root = f"/api/care/{pet_id}"
    tomorrow = today + timedelta(days=1)
    task = {
        "kind": "medicine",
        "title": "恢复情况跟进",
        "instruction": "依照医嘱每日记录",
        "start_date": str(today),
        "end_date": str(tomorrow),
    }
    assert client.get(root, headers=doctor).status_code == 403
    assert client.post(root + "/tasks", headers=doctor, json=task).status_code == 403
    _assign_doctor(client, owner, doctor, pet_id)
    assert pet_id in {p["id"] for p in client.get("/api/care/pets", headers=doctor).json()}
    assert pet_id not in {p["id"] for p in client.get("/api/care/pets", headers=doctor2).json()}
    assert client.post(root + "/tasks", headers=owner, json=task).status_code == 403
    assert client.post(root + "/tasks", headers=doctor2, json=task).status_code == 403

    medicine = client.post(root + "/tasks", headers=doctor, json=task)
    assert medicine.status_code == 200, medicine.text
    medicine_id = medicine.json()["id"]
    followup_task = {**task, "kind": "followup", "title": "复诊确认"}
    assert client.post(root + "/tasks", headers=doctor, json=followup_task).status_code == 422
    followup = client.post(
        root + "/tasks", headers=doctor, json={**followup_task, "start_date": str(tomorrow)}
    )
    assert followup.status_code == 200, followup.text
    followup_id = followup.json()["id"]

    def task_url(task_id, action):
        return f"/api/care/tasks/{task_id}/{action}"

    medicine_checkin = task_url(medicine_id, "checkin")
    followup_checkin = task_url(followup_id, "checkin")
    assert client.post(followup_checkin, headers=owner, json={}).status_code == 400
    assert client.post(medicine_checkin, headers=owner2, json={}).status_code == 403
    assert client.post(medicine_checkin, headers=doctor, json={}).status_code == 403
    assert client.post(medicine_checkin, headers=owner, json={"note": "已执行"}).status_code == 200
    assert client.post(medicine_checkin, headers=owner, json={}).status_code == 409

    monkeypatch.setattr(care, "care_today", lambda: tomorrow)
    assert client.post(medicine_checkin, headers=owner, json={"note": "继续观察"}).status_code == 200
    assert client.post(followup_checkin, headers=owner, json={"note": "已复诊"}).status_code == 200

    review = task_url(medicine_id, "review")
    note = {"note": "已确认执行，结束本次跟踪"}
    assert client.post(review, headers=owner, json=note).status_code == 403
    assert client.post(review, headers=doctor2, json=note).status_code == 403
    assert client.post(review, headers=doctor, json={"note": " "}).status_code == 422
    assert client.post(review, headers=doctor, json=note).status_code == 200
    assert client.post(review, headers=doctor, json=note).status_code == 409
    assert client.post(medicine_checkin, headers=owner, json={}).status_code == 400
    assert client.post(task_url(followup_id, "review"), headers=doctor, json=note).status_code == 200

    overview = client.get(root, headers=owner).json()
    assert overview["today"] == str(tomorrow)
    medication, followup = overview["tasks"]
    assert [row["note"] for row in medication["checkins"]] == ["已执行", "继续观察"]
    assert medication["expected"] == 2
    assert followup["expected"] == len(followup["checkins"]) == 1
    for archived in (medication, followup):
        assert archived["status"] == "reviewed"
        assert archived["review_note"] == note["note"]
        assert archived["reviewed_at"]
        assert not archived["can_checkin"]
        assert not archived["can_review"]


def test_deleting_pet_clears_care_records(client, pet_id, owner, doctor, today):
    _assign_doctor(client, owner, doctor, pet_id)
    root = f"/api/care/{pet_id}"
    weight = client.post(root + "/weights", headers=owner, json={"measured_date": str(today), "weight": 4.25})
    assert weight.status_code == 200, weight.text
    task = client.post(
        root + "/tasks",
        headers=doctor,
        json={
            "kind": "followup",
            "title": "复诊确认",
            "instruction": "记录到院情况",
            "start_date": str(today),
            "end_date": str(today),
        },
    )
    assert task.status_code == 200, task.text
    task_id = task.json()["id"]
    assert client.post(f"/api/care/tasks/{task_id}/checkin", headers=owner, json={}).status_code == 200

    assert client.delete(f"/api/pet/{pet_id}", headers=owner).status_code == 200
    with SessionLocal() as db:
        assert db.get(WeightRecord, weight.json()["id"]) is None
        assert db.get(CareTask, task_id) is None
        assert db.query(CareCheckin).filter_by(task_id=task_id).count() == 0
