import re
from datetime import date
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.care import CareTask, WeightRecord
from app.models.medical_record import MedicalRecord
from app.models.pet import Pet
from app.models.reminder import Reminder
from app.models.vaccine_record import VaccineRecord
from app.schemas.ai import CompanionIn, CompanionLink, CompanionOut
from app.services import ollama_ai
from app.services.vaccine_schedule import has_newer_vaccination, is_current_reminder


def _pet_link(label: str, path: str, pet: Pet) -> CompanionLink:
    key = "pet" if path == "/care" else "petId"
    return CompanionLink(label=label, path=path, query={key: str(pet.id)})


def _weight(db: Session, pet: Pet) -> tuple[str, CompanionLink]:
    records = db.scalars(select(WeightRecord).where(WeightRecord.pet_id == pet.id)
                         .order_by(WeightRecord.measured_date.desc()).limit(2)).all()
    if records:
        latest = records[0]
        answer = f"{pet.name}最近一次称重是 {latest.measured_date}，体重 {latest.weight:.2f} kg。"
        if len(records) == 2:
            delta = latest.weight - records[1].weight
            answer += (f"比上次{'增加' if delta > 0 else '减少'}了 {abs(delta):.2f} kg。"
                       if delta else "和上一次持平。")
    elif pet.weight is not None and pet.weight > 0:
        answer = f"{pet.name}的档案体重为 {pet.weight:.2f} kg，还没有按日期记录的称重。"
    else:
        answer = f"{pet.name}还没有体重记录，可以先记下第一次称重。"
    return answer, _pet_link("打开体重日记", "/care", pet)


def _care(db: Session, pet: Pet, today: date) -> tuple[str, CompanionLink]:
    tasks = db.scalars(select(CareTask).where(CareTask.pet_id == pet.id, CareTask.status == "active")
                       .options(selectinload(CareTask.checkins)).order_by(CareTask.end_date, CareTask.id)).all()
    active_today = [task for task in tasks if task.start_date <= today <= task.end_date]
    pending = [task.title for task in active_today if not any(c.check_date == today for c in task.checkins)]
    if pending:
        titles = "、".join(pending[:3])
        answer = f"{pet.name}今天还有 {len(pending)} 项照护可以反馈：{titles}{'等' if len(pending) > 3 else ''}。打开日记可查看医生写的安排。"
    elif active_today:
        answer = f"{pet.name}今天的 {len(active_today)} 项照护已经反馈。"
    elif future := [task for task in tasks if task.start_date > today]:
        next_task = min(future, key=lambda task: task.start_date)
        answer = f"{pet.name}今天没有照护打卡。接下来的安排是 {next_task.start_date} 的「{next_task.title}」。"
    else:
        answer = f"{pet.name}今天没有可以打卡的照护安排。"
    return answer, _pet_link("查看照护安排", "/care", pet)


def _vaccine(db: Session, pet: Pet, today: date) -> tuple[str, CompanionLink]:
    records = db.scalars(select(VaccineRecord).where(VaccineRecord.pet_id == pet.id, ~has_newer_vaccination())
                         .order_by(VaccineRecord.vaccinate_date.desc(), VaccineRecord.id.desc())).all()
    scheduled = [record for record in records if record.next_date is not None]
    upcoming = [record for record in scheduled if record.next_date >= today]
    if upcoming:
        record = min(upcoming, key=lambda row: row.next_date)
        answer = f"{pet.name}档案中下一项是「{record.vaccine_name}」，登记的日期是 {record.next_date}。"
    elif scheduled:
        record = max(scheduled, key=lambda row: row.next_date)
        answer = f"{pet.name}档案中最近登记的「{record.vaccine_name}」下次日期是 {record.next_date}，已过这个日期。可联系接诊医生确认安排。"
    elif records:
        answer = f"{pet.name}最近一条疫苗或驱虫记录是 {records[0].vaccinate_date} 的「{records[0].vaccine_name}」。档案里还没有下次日期。"
    else:
        answer = f"{pet.name}的档案还没有疫苗或驱虫记录。"
    return answer, _pet_link("打开疫苗与驱虫记录", "/vaccine", pet)


def _visit(db: Session, pet: Pet) -> tuple[str, CompanionLink]:
    record = db.scalar(select(MedicalRecord).where(MedicalRecord.pet_id == pet.id)
                       .order_by(MedicalRecord.visit_date.desc(), MedicalRecord.id.desc()).limit(1))
    if record:
        answer = f"{pet.name}最近一次就诊是 {record.visit_date}。"
        if record.diagnosis:
            answer += f"病历上的医生诊断：{record.diagnosis}"
        else:
            answer += "可以打开原病历查看医生写的记录。"
    else:
        answer = f"{pet.name}的档案还没有就诊记录。"
    return answer, _pet_link("打开原病历", "/medical", pet)


def _reminders(db: Session, pet: Pet) -> tuple[str, CompanionLink]:
    rows = db.scalars(select(Reminder).where(Reminder.pet_id == pet.id, Reminder.user_id == pet.owner_id,
                                            Reminder.status == 0, is_current_reminder())
                     .order_by(Reminder.remind_date, Reminder.id).limit(3)).all()
    if rows:
        lines = "\n".join(f"{row.remind_date} · {row.title}" for row in rows)
        answer = f"{pet.name}最近的未读提醒：\n{lines}"
    else:
        answer = f"{pet.name}暂时没有未读提醒。"
    return answer, CompanionLink(label="打开小提醒", path="/reminder")


def _guess_intent(question: str):
    question = re.sub(r"[？?。！!]+$", "", question.strip())
    # Route explicit record requests only. A symptom can mention the same topic.
    patterns = (
        ("vaccine", r"(?:下次|最近)(?:什么时候|哪天)(?:打疫苗|接种(?:疫苗)?|驱虫)|(?:查一下|看看|最近的)?(?:疫苗|接种|驱虫)记录"),
        ("visit", r"(?:上次|最近(?:一次)?)(?:就诊|看病)(?:记录是什么|时医生怎么说|时间|情况)?|(?:查一下|看看|最近的)?病历|医生诊断是什么"),
        ("reminders", r"(?:我)?(?:还有|有)?哪些(?:待看的|未读)?提醒|(?:查一下|看看|最近的|未读|我的)?提醒"),
        ("care", r"(?:今天|最近)(?:还有|有|有什么|有哪些)?(?:要)?(?:打卡|护理任务|照护任务|复诊|用药安排)(?:吗)?|(?:查一下|看看)?(?:照护安排|护理任务|用药安排)"),
        ("outing", r"(?:今天|现在)适合(?:遛狗|出门|散步)吗|哪里能看今天是否适合外出|今天(?:的天气怎么样|会下雨吗)"),
        ("weight", r"(?:最近(?:一次)?|上次)(?:的)?(?:体重|称重)(?:是?多少|记录)?|(?:它|宠物)?(?:现在)?(?:多重|几斤)|(?:查一下|看看)?体重记录"),
    )
    return next((intent for intent, pattern in patterns if re.fullmatch(pattern, question)), None)


def everyday_guide(question: str, species: str) -> Optional[str]:
    # Small, low-risk offline guide for common questions when a local model is unavailable.
    if any(word in question for word in ("喝水", "饮水", "水碗")):
        return "准备随时能喝到的清洁饮水，每天换水并清洗水碗。如果饮水量或排尿突然明显改变，记下变化并咨询兽医。"
    if any(word in question for word in ("刷牙", "清洁牙齿")):
        return "可以从短时间接触嘴边开始，宠物放松时再逐渐接触刷牙用品。选择适用于该宠物的用品，关于口腔检查或牙龈异常可以向兽医咨询。"
    if any(word in question for word in ("洗澡", "梳毛", "掉毛")):
        return "先让宠物熟悉梳子，从它能放松接受的地方轻轻梳起，时间短一点。皮肤发红、持续抓挠或出现明显秃斑时，适合请兽医检查。"
    if any(word in question for word in ("换粮", "吃什么", "喂食", "挑食", "减肥")):
        return f"选择适合{species}和它年龄阶段的主食。换主食时逐步过渡，记下主食、零食和体重的变化。如果需要专门处理体重或进食问题，可把记录带给兽医一起评估。"
    if any(word in question for word in ("玩具", "室内玩", "陪玩", "无聊", "运动")):
        return "可以每天安排短一点的互动，选尺寸合适、没有易脱落小零件的玩具。让宠物自己选择参与或休息，定期换一换玩法。"
    return None


def urgent_guide(question: str) -> Optional[str]:
    if "猫" in question and re.search(r"尿不出来|尿不出尿|尿不出|(?:没尿|没有尿)(?:[。？！!?]|$)", question):
        return "如果猫正在反复尝试排尿却尿不出来，请立刻联系动物急诊。告诉兽医最后一次看到正常排尿的时间。"
    if any(word in question for word in ("呼吸困难", "喘不过气", "窒息", "昏迷", "失去意识", "抽搐", "中毒", "误食药", "误食毒", "严重出血", "大量出血", "热射病", "中暑")):
        return "如果这种情况正在发生，请现在联系附近的动物急诊或接诊兽医，并按对方的指导尽快就医。可以告诉对方宠物种类、症状和开始时间。"
    return None


def dog_food_change_guide(question: str) -> Optional[str]:
    # Match the standalone question only. Extra symptoms or context need their own assessment.
    if re.fullmatch(
        r"(?:我家|我的)?(?:小狗|狗狗|狗|它)?(?:之前|以前|原来)(?:特别|很)?"
        r"(?:喜欢|爱)吃的(?:这款|这袋)?狗粮[，,\s]*(?:现在|最近)"
        r"(?:不喜欢吃|不喜欢|不爱吃|不肯吃|不吃)了?[。！?？.!]?",
        question.strip(),
    ):
        return ollama_ai.DOG_FOOD_CHANGE_GUIDE
    return None


def _food_follow_up(data: CompanionIn, pet: Pet) -> Optional[str]:
    if not data.history or "狗粮" not in data.history[-1].question:
        return None
    confirmation = re.fullmatch(
        r"(?:目前|现在)?(?:是|就)?只(?:是)?对(?:这个|这款|这一款|这袋)(?:狗粮|粮)"
        r"(?:不好了|不爱吃了?|不喜欢了?|没兴趣了?)[。！.!]?",
        data.question,
    )
    if confirmation:
        return f"明白了，{pet.name}目前只对这款粮没兴趣。这个变化持续多久了？最近有刚开一袋新粮，或觉得这袋粮的气味和平时不一样吗？"
    return None


def respond(data: CompanionIn, pet: Pet, db: Session, today: date) -> CompanionOut:
    urgent = urgent_guide(data.question)
    if urgent:
        return CompanionOut(answer=urgent, source="guide")

    intent = data.intent or _guess_intent(data.question)
    if intent == "outing":
        return CompanionOut(answer="到小窝的「出门看看」，选城市和宠物，就能看今天剩余的天气和活动建议。",
                            source="guide", links=[CompanionLink(label="出门看看", path="/dashboard", query={"section": "outing"})])
    if intent == "weight":
        answer, link = _weight(db, pet)
    elif intent == "care":
        answer, link = _care(db, pet, today)
    elif intent == "vaccine":
        answer, link = _vaccine(db, pet, today)
    elif intent == "visit":
        answer, link = _visit(db, pet)
    elif intent == "reminders":
        answer, link = _reminders(db, pet)
    else:
        if follow_up := _food_follow_up(data, pet):
            return CompanionOut(answer=follow_up, source="guide")
        if not data.history and (guide := dog_food_change_guide(data.question)):
            return CompanionOut(answer=guide, source="guide")
        model = ollama_ai.health_qa(
            data.question, pet.species, pet_name=pet.name, history=data.history, timeout=60,
        )
        if model["ok"]:
            return CompanionOut(answer=model["answer"], source="model")
        guide = everyday_guide(data.question, pet.species)
        if guide:
            return CompanionOut(answer=guide, source="guide")
        return CompanionOut(ok=False, answer="通用问答暂时不可用。你仍可以问我最近的体重、疫苗日期、就诊记录或今天的照护安排。",
                            source="unavailable")
    return CompanionOut(answer=answer, source="records", links=[link])
