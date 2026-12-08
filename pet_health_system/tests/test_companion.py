import base64
import json
from datetime import timedelta
from io import BytesIO
from types import SimpleNamespace

import httpx
import pytest

from app.api.care import care_today


def _pet(client, token, name="陪伴测试", species="猫"):
    response = client.post("/api/pet", headers=token, json={"name": name, "species": species})
    assert response.status_code == 200, response.text
    return response.json()["id"]


def test_companion_reads_specific_pet_records_and_uses_visit_date(client, owner, owner2, monkeypatch):
    from app.services import ollama_ai

    def unexpected_model(*args, **kwargs):
        raise AssertionError("查询档案不应调用模型")

    monkeypatch.setattr(ollama_ai, "health_qa", unexpected_model)
    pet_id = _pet(client, owner)
    today = care_today()
    weight = client.post(f"/api/care/{pet_id}/weights", headers=owner,
                         json={"measured_date": str(today), "weight": 4.25})
    assert weight.status_code == 200, weight.text
    vaccine_date = today + timedelta(days=30)
    vaccine = client.post("/api/vaccine", headers=owner, json={
        "pet_id": pet_id, "vaccine_name": "档案中的疫苗", "vaccinate_date": str(today), "next_date": str(vaccine_date),
    })
    assert vaccine.status_code == 200, vaccine.text
    path = "/api/ai/companion"
    weight_question = {"pet_id": pet_id, "question": "最近称重是多少？"}
    assert client.post(path, headers=owner2, json=weight_question).status_code == 403
    weight_answer = client.post(path, headers=owner, json=weight_question).json()
    assert weight_answer["source"] == "records" and "4.25 kg" in weight_answer["answer"]
    assert weight_answer["links"][0]["query"] == {"pet": str(pet_id)}
    vaccine_answer = client.post(path, headers=owner, json={
        "pet_id": pet_id, "question": "下次什么时候接种？",
    }).json()
    assert vaccine_answer["source"] == "records" and str(vaccine_date) in vaccine_answer["answer"]
    assert str(vaccine_date - timedelta(days=3)) not in vaccine_answer["answer"]


def test_companion_reports_model_fallback_and_urgent_priority(client, owner, monkeypatch):
    from app.services import ollama_ai

    monkeypatch.setattr(ollama_ai, "health_qa", lambda *args, **kwargs: {"ok": False, "answer": "offline"})
    pet_id = _pet(client, owner)

    def ask(question, **kwargs):
        return client.post("/api/ai/companion", headers=owner,
                           json={"pet_id": pet_id, "question": question, **kwargs}).json()

    assert ask("如何准备水碗？")["source"] == "guide"
    assert ask("为什么它有奇怪的小习惯？")["source"] == "unavailable"
    urgent = ask("宠物突然呼吸困难，怎么办？", intent="weight")
    assert urgent["source"] == "guide" and "急诊" in urgent["answer"]
    urinary = ask("猫一直跑猫砂盆，但尿不出来。")
    assert urinary["source"] == "guide" and "立刻联系动物急诊" in urinary["answer"]


@pytest.mark.parametrize("question", [
    "猫最近体重下降，吃得也少，怎么办？",
    "狗散步回来一瘸一拐，需要先看什么？",
    "打完疫苗后它一直吐，怎么办？",
    "猫最近一直抓耳朵，之前做过驱虫，可能是什么原因？",
])
def test_health_questions_with_record_keywords_use_model(client, owner, monkeypatch, question):
    from app.services import ollama_ai

    def model(current_question, species, *, pet_name, history, timeout):
        assert current_question == question
        assert history[0].question == "狗粮怎么保存？"
        return {"ok": True, "answer": "模型给出健康排查建议。"}

    monkeypatch.setattr(ollama_ai, "health_qa", model)
    pet_id = _pet(client, owner)
    response = client.post("/api/ai/companion", headers=owner, json={
        "pet_id": pet_id,
        "question": question,
        "history": [{"question": "狗粮怎么保存？", "answer": "记录开袋时间。"}],
    })
    assert response.status_code == 200 and response.json()["source"] == "model"


def test_companion_uses_configured_local_model_for_open_question(client, owner, monkeypatch):
    from app.services import ollama_ai

    def completion(request):
        assert str(request.url) == "http://127.0.0.1:18083/v1/chat/completions"
        body = json.loads(request.content)
        assert "互动游戏" in body["messages"][1]["content"]
        assert "照片" not in body["messages"][1]["content"]
        return httpx.Response(200, json={"choices": [{"message": {"content": "可以试着藏一个熟悉的玩具。"}}]})

    monkeypatch.setattr(ollama_ai, "LOCAL_AI_CHAT_URL", "http://127.0.0.1:18083/v1/chat/completions")
    monkeypatch.setattr(ollama_ai, "httpx", SimpleNamespace(
        Client=lambda **kwargs: httpx.Client(transport=httpx.MockTransport(completion), **kwargs),
        HTTPError=httpx.HTTPError,
        ConnectError=httpx.ConnectError,
        TimeoutException=httpx.TimeoutException,
    ))
    pet_id = _pet(client, owner)
    answer = client.post("/api/ai/companion", headers=owner,
                         json={"pet_id": pet_id, "question": "有什么互动游戏？"}).json()
    assert answer["ok"] and answer["source"] == "model" and "熟悉的玩具" in answer["answer"]


def test_avatar_follows_profile_photo_and_rejects_invalid_style(client, owner, owner2):
    pet_id = _pet(client, owner, species="兔")
    path = f"/api/consultation/avatar/{pet_id}"
    assert client.get(path, headers=owner2).status_code == 403
    assert client.get(path, headers=owner).json()["template"] == "rabbit"
    response = client.post(path, headers=owner, json={"template": "rabbit", "fur_color": "#dfbc90"})
    assert response.status_code == 200, response.text
    assert client.post(path, headers=owner, json={"template": "unsupported"}).status_code == 422

    png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+/NkUAAAAASUVORK5CYII=")
    try:
        uploaded = client.post(f"/api/pet/{pet_id}/photo", headers=owner,
                               files={"file": ("rabbit.png", BytesIO(png), "image/png")})
        assert uploaded.status_code == 200, uploaded.text
        new_avatar = client.get(path, headers=owner).json()
        assert new_avatar["photo_path"] == uploaded.json()["photo"]
        assert new_avatar["fur_color"] == "#dfbc90"
    finally:
        client.delete(f"/api/pet/{pet_id}", headers=owner)


def test_food_change_guide_in_both_assistants(client, owner, monkeypatch):
    from app.services import ollama_ai

    def unexpected_model(*args, **kwargs):
        raise AssertionError("The standalone food-change question uses the care guide")

    monkeypatch.setattr(ollama_ai, "health_qa", unexpected_model)
    pet_id = _pet(client, owner, "花卷", "狗")
    question = "我家狗之前特别喜欢吃的狗粮，现在不喜欢了。"
    response = client.post("/api/ai/ask", headers=owner, json={"question": question, "pet_type": "狗"})
    assert response.status_code == 200
    answer = response.json()["answer"]
    assert "### 什么时候联系兽医" in answer and "**看看这袋粮**" in answer
    response = client.post("/api/ai/companion", headers=owner, json={"pet_id": pet_id, "question": question})
    assert response.status_code == 200
    assert response.json()["source"] == "guide"
    assert response.json()["answer"] == answer


def test_companion_advances_after_owner_confirms_only_one_food(client, owner, monkeypatch):
    from app.services import ollama_ai

    calls = []

    def model(*args, **kwargs):
        calls.append(args)
        return {"ok": True, "answer": "模型收到新问题。"}

    monkeypatch.setattr(ollama_ai, "health_qa", model)
    pet_id = _pet(client, owner, "花卷", "狗")
    data = {
        "pet_id": pet_id,
        "question": "目前是只对这个狗粮不好了",
        "history": [{
            "question": "我家狗之前特别喜欢吃的狗粮，现在不喜欢了",
            "answer": "是只对这款狗粮没兴趣，还是其他零食也不想吃？",
        }],
    }
    response = client.post("/api/ai/companion", headers=owner, json=data)
    assert response.status_code == 200, response.text
    answer = response.json()
    assert answer["source"] == "guide"
    assert "持续多久" in answer["answer"] and "花卷" in answer["answer"]
    assert "零食" not in answer["answer"]
    assert not calls

    response = client.post("/api/ai/companion", headers=owner, json={**data, "history": []})
    assert response.json()["source"] == "model"
    assert len(calls) == 1
