import logging
from urllib.parse import urlsplit

import httpx

from app.config import LOCAL_AI_CHAT_URL, LOCAL_AI_MODEL, OLLAMA_MODEL, OLLAMA_URL

logger = logging.getLogger(__name__)

# 所有回答最后都要带这句，防止用户把模型输出当成诊断
DISCLAIMER = (
    "\n\n【提示】以上内容由本地模型根据通用知识生成，仅供了解参考，"
    "不能替代执业兽医的检查与诊断。宠物如有异常请及时到正规医院就诊。"
)

SYSTEM_ROLE = "你是一名宠物护理科普助手，只讲通用养护常识，不做疾病诊断，不开药。"


def _call_ollama(prompt: str, timeout: float = 120.0) -> dict:
    """调本地模型，返回 {ok, answer} 结构。"""
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        # 小模型温度调低一点，答案稳定一些
        "options": {"temperature": 0.3, "num_predict": 400},
    }
    try:
        with httpx.Client(timeout=timeout, trust_env=False) as client:
            if LOCAL_AI_CHAT_URL:
                endpoint = urlsplit(LOCAL_AI_CHAT_URL)
                if endpoint.scheme not in ("http", "https") or endpoint.hostname not in ("localhost", "127.0.0.1", "::1"):
                    raise ValueError("LOCAL_AI_CHAT_URL must reference a local inference server")
                response = client.post(LOCAL_AI_CHAT_URL, json={
                    "model": LOCAL_AI_MODEL,
                    "messages": [{"role": "system", "content": SYSTEM_ROLE}, {"role": "user", "content": prompt}],
                    "stream": False,
                    "temperature": 0.3,
                    "max_tokens": 300,
                })
                response.raise_for_status()
                text = (response.json()["choices"][0]["message"].get("content") or "").strip()
            else:
                response = client.post(OLLAMA_URL, json=payload)
                response.raise_for_status()
                text = response.json().get("response", "").strip()
            if not text:
                return {"ok": False, "answer": "模型没有返回内容，请稍后再试。" + DISCLAIMER}
            return {"ok": True, "answer": text + DISCLAIMER}
    except httpx.ConnectError:
        return {"ok": False, "answer": "本地问答服务暂时没有连接上。"}
    except httpx.TimeoutException:
        return {"ok": False, "answer": "本地问答响应超时，请稍后再试。"}
    except (httpx.HTTPError, ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
        logger.warning("Local AI request failed (%s)", type(exc).__name__)
        return {"ok": False, "answer": "本地问答服务暂时不可用。"}


# 1. 病历摘要
def medical_summary(record_text: str) -> dict:
    prompt = f"""{SYSTEM_ROLE}

下面是一条宠物就诊记录，请用100字左右的通俗语言概括：病情、医生诊断、主要处理方式，
再补一句复查或护理注意事项。不要编造记录里没有的内容。

记录：
{record_text}

摘要："""
    return _call_ollama(prompt)


# 2. 宠物健康问答
def health_qa(question: str, pet_type: str = "猫", *, timeout: float = 120.0) -> dict:
    prompt = f"""{SYSTEM_ROLE}

宠物类型：{pet_type}
主人问题：{question}

请用简单的科普语言回答，控制在200字以内。如果问题涉及具体用药剂量、
急症处理或者可能危及生命的情况，提醒尽快送医，不要给具体药品和剂量。

回答："""
    return _call_ollama(prompt, timeout=timeout)


# 3. 疫苗和日常养护建议
def vaccine_advice(species: str, breed: str, history: str) -> dict:
    prompt = f"""{SYSTEM_ROLE}

宠物：{species}，品种：{breed}
已有接种记录：{history}

请结合上面的记录，说说这类宠物常见的疫苗防护范围、一般间隔时间的常识，
以及日常养护上该注意什么。不要指定疫苗品牌，也不要替兽医确定接种方案。
控制在250字以内。

建议："""
    return _call_ollama(prompt)
