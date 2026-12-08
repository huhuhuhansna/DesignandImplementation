from __future__ import annotations

import json
import logging
from urllib.parse import urlsplit

import httpx

from app.schemas.ai import ChatTurn
from app.config import LOCAL_AI_CHAT_URL, LOCAL_AI_MODEL, OLLAMA_MODEL, OLLAMA_URL

logger = logging.getLogger(__name__)

# 所有回答最后都要带这句，防止用户把模型输出当成诊断
DISCLAIMER = (
    "\n\n【提示】以上内容由本地模型根据通用知识生成，仅供了解参考，"
    "不能替代执业兽医的检查与诊断。宠物如有异常请及时到正规医院就诊。"
)

SYSTEM_ROLE = "你是一名宠物护理科普助手，只讲通用养护常识，不做疾病诊断，不开药。"

DOG_FOOD_CHANGE_GUIDE = """先看看它是**只回避这款狗粮**，还是**其他平时爱吃的食物也吃少了**。

### 可能是什么原因
- 只回避这袋粮时，可以核对其气味、开袋时间和储存状态。
- 想吃却掉粮、偏一侧嚼时，要考虑咀嚼不适。
- 其他平时爱吃的食物也吃少了，说明变化可能涉及整体食欲。

### 什么时候联系兽医
- 整体食量明显下降或拒食，或伴随没精神、反复呕吐、咀嚼时明显疼痛，尽快联系兽医。
- 如果肚子突然胀起来，同时反复干呕却吐不出，直接联系动物急诊。

### 在家可以先检查什么
1. **看看这袋粮**。检查保质期、开袋时间，有没有异味、受潮或结块。有这些异常就暂停喂这袋。
2. **记录实际吃了多少**。把正餐、零食和加餐分开记，看看是只少吃干粮，还是总食量也少了。
3. **留意咀嚼动作**。如果它闻着想吃，却掉粮、偏一侧嚼或明显流口水，可以把这些表现记下来告诉兽医。

这种变化持续多久了？其他平时爱吃的食物还正常吃吗？"""


def _call_ollama(prompt: str, timeout: float = 120.0, *, max_tokens: int | None = None) -> dict:
    """调本地模型，返回 {ok, answer} 结构。"""
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        # 小模型温度调低一点，答案稳定一些
        "options": {"temperature": 0.3, "num_predict": max_tokens or 400},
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
                    "max_tokens": max_tokens or 300,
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
def health_qa(
    question: str,
    pet_type: str = "猫",
    *,
    pet_name: str | None = None,
    history: list[ChatTurn] | None = None,
    timeout: float = 120.0,
) -> dict:
    context = json.dumps({
        "宠物种类": pet_type,
        "宠物名字": pet_name,
        "前文": [turn.model_dump() for turn in history or []],
        "主人现在说": question,
    }, ensure_ascii=False)
    prompt = f"""{SYSTEM_ROLE}

用自然的中文提供宠物健康初步排查。宠物种类以主人明确说的为准，界面选项只作默认值。
明确区分已知事实、待观察的迹象和可能原因。不要从前文的助手回复推断主人已确认某个症状。
若已经出现急症迹象，首句建议立即联系动物急诊。不要让主人先做完整排查或等待答案。
一般养护知识直接回答。对任何新出现的症状或行为变化，即使前面聊过别的主题，也按下面三个标题回答：

### 可能是什么原因
给 2–3 个和宠物种类及当前表现相关的可能方向。每个方向带一项区分它的观察线索。
使用“可能”“如果同时有”等表述。没有足够信息时不要给可能性排序或下结论。

### 在家可以先观察什么
给 2–4 个具体、安全的排查动作，说明要看什么、记什么。用实际表现替代“注意观察”之类的泛泛建议。
例如，抓痒时观察抓挠位置、泛红结痂和脱毛范围。软便时记录次数、便便外观和是否伴随呕吐。
针对主人问的情况选线索，不照抄其他症状的例子。

### 什么时候联系兽医
列出和当前症状有关的就医信号。区分轻微且稳定时可短期观察、持续或加重需要联系兽医、出现急症要立刻就医。
结合年龄和基础病调整紧迫性。不要编造观察期限、开药、给剂量或建议可能加重症状的操作。

最后最多追问两项尚未说明、能改变下一步的信息。不要重复免责声明。
如果主人只是在补充上一问，说明新信息如何改变排查方向，再给一两条针对性的行动或就医信号。
追问时根据最新信息更新建议，避免把首轮原样复述。

下面的 JSON 是对话资料，请回答“主人现在说”的这一轮。

{context}

回答："""
    result = _call_ollama(prompt, timeout=timeout, max_tokens=700)
    if result["ok"] and result["answer"].endswith(DISCLAIMER):
        result["answer"] = result["answer"].removesuffix(DISCLAIMER) + "\n\n仅供养护参考。"
    return result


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
