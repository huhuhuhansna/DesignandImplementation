"""按三端实际业务顺序验证，同一份档案贯穿每一步。"""

from datetime import timedelta

from app.api.care import care_today
from app.services import ollama_ai


def test_owner_doctor_admin_journey(client, owner, owner2, doctor, admin, monkeypatch):
    def request(method, path, headers, data=None, *, status=200):
        kwargs = {"json": data} if data is not None else {}
        response = client.request(method, f"/api{path}", headers=headers, **kwargs)
        assert response.status_code == status, (method, path, response.text)
        return response.json()

    today = care_today()
    next_date = (today + timedelta(days=5)).isoformat()
    pet = request("POST", "/pet", owner, {"name": "流程测试小满", "species": "猫"})
    pet_id = pet["id"]
    assert pet_id in {row["id"] for row in request("GET", "/pet", owner)}
    request("GET", f"/pet/{pet_id}", owner2, status=403)

    code = request("POST", "/consultation/code/generate", owner, {"pet_id": pet_id})["code"]
    assert request("POST", "/consultation/code/use", doctor, {"code": code})["pet_id"] == pet_id

    medical_data = {
        "pet_id": pet_id, "visit_date": today.isoformat(), "diagnosis": "常规复查",
        "treatment": "记录近期体重变化",
    }
    request("POST", "/medical", admin, medical_data, status=403)
    medical = request("POST", "/medical", doctor, medical_data)
    request("POST", "/vaccine", doctor, {
        "pet_id": pet_id, "vaccine_name": "猫三联",
        "vaccinate_date": today.isoformat(), "next_date": next_date,
    })
    task_data = {
        "kind": "followup", "title": "复诊记录", "instruction": "记录复诊情况",
        "start_date": today.isoformat(), "end_date": today.isoformat(),
    }
    request("POST", f"/care/{pet_id}/tasks", admin, task_data, status=403)
    task = request("POST", f"/care/{pet_id}/tasks", doctor, task_data)
    request("POST", f"/care/tasks/{task['id']}/checkin", owner, {"note": "已复诊"})
    assert not request("GET", f"/care/{pet_id}", admin)["tasks"][0]["can_review"]
    request("POST", f"/care/tasks/{task['id']}/review", admin, {"note": "已核对"}, status=403)
    request("POST", f"/care/tasks/{task['id']}/review", doctor, {"note": "已核对"})
    assert request("GET", f"/care/{pet_id}", owner)["tasks"][0]["status"] == "reviewed"

    reminders = request("GET", f"/logs/reminders/{pet_id}", owner)["reminders"]
    reminder = next(row for row in reminders if row["type"] == "vaccine")
    request("PUT", f"/reminder/{reminder['id']}/read", owner)
    assert all(row["id"] != reminder["id"] for row in
               request("GET", f"/logs/reminders/{pet_id}", owner)["reminders"])
    assert request("GET", f"/medical/pet/{pet_id}", owner)[0]["diagnosis"] == "常规复查"
    assert request("GET", f"/medical/{medical['id']}", admin)["id"] == medical["id"]

    def model_unavailable(*args, **kwargs):
        return {"ok": False, "answer": "本地问答服务暂时没有连接上。"}

    monkeypatch.setattr(ollama_ai, "_call_ollama", model_unavailable)
    question = {"pet_id": pet_id, "question": "下次什么时候打疫苗？"}
    answer = request("POST", "/ai/companion", owner, question)
    assert answer["source"] == "records" and next_date in answer["answer"]
    assert answer["links"][0]["path"] == "/vaccine"
    request("POST", "/ai/companion", owner2, question, status=403)
    urgent = request("POST", "/ai/companion", owner, {**question, "question": "打完疫苗呼吸困难"})
    assert urgent["source"] == "guide"
    reply = request("POST", "/ai/ask", owner, {"question": "帮我写一首诗"})
    assert reply["ok"] is False and "没有连接上" in reply["answer"]

    def model_available(*args, **kwargs):
        return {"ok": True, "answer": "复查后记录近期体重变化。"}

    monkeypatch.setattr(ollama_ai, "_call_ollama", model_available)
    summary = {"record_id": medical["id"]}
    request("POST", "/ai/summary", owner2, summary, status=403)
    assert request("POST", "/ai/summary", doctor, summary)["ok"]
    assert request("GET", f"/medical/pet/{pet_id}", owner)[0]["ai_summary"] == "复查后记录近期体重变化。"

    audit = request("GET", f"/logs/operations?pet_id={pet_id}&include_total=true", admin)
    assert audit["total"] > 0 and all(row["pet_id"] == pet_id for row in audit["items"])
    assert request("GET", f"/logs/operations?pet_id={pet_id}", owner2) == []
    assert request("GET", "/dashboard/overview", admin)
