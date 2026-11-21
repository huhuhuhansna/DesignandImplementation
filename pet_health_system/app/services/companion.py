from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.care import CareTask, WeightRecord
from app.models.medical_record import MedicalRecord
from app.models.pet import Pet
from app.models.reminder import Reminder
from app.models.vaccine_record import VaccineRecord
from app.schemas.ai import CompanionIn, CompanionLink, CompanionOut
from app.services import ollama_ai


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
    records = db.scalars(select(VaccineRecord).where(VaccineRecord.pet_id == pet.id)
                         .order_by(VaccineRecord.vaccinate_date.desc(), VaccineRecord.id.desc())).all()
    latest_by_name = {}
    for record in records:
        latest_by_name.setdefault(record.vaccine_name.strip().casefold(), record)
    scheduled = [record for record in latest_by_name.values() if record.next_date is not None]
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
                                            Reminder.status == 0)
                     .order_by(Reminder.remind_date, Reminder.id).limit(3)).all()
    if rows:
        lines = "\n".join(f"{row.remind_date} · {row.title}" for row in rows)
        answer = f"{pet.name}最近的未读提醒：\n{lines}"
    else:
        answer = f"{pet.name}暂时没有未读提醒。"
    return answer, CompanionLink(label="打开小提醒", path="/reminder")


def _guess_intent(question: str):
    patterns = (
        ("vaccine", ("疫苗", "接种", "驱虫")),
        ("visit", ("上次就诊", "最近就诊", "上次看病", "病历", "医生诊断")),
        ("reminders", ("提醒",)),
        ("care", ("打卡", "护理任务", "照护", "复诊", "用药安排")),
        ("outing", ("遛狗", "出门", "散步", "天气", "下雨")),
        ("weight", ("体重", "最近称重", "多重", "几斤", "重了", "称过")),
    )
    return next((intent for intent, names in patterns if any(name in question for name in names)), None)


def everyday_guide(question: str, species: str) -> str | None:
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


def urgent_guide(question: str) -> str | None:
    if any(word in question for word in ("呼吸困难", "喘不过气", "窒息", "昏迷", "失去意识", "抽搐", "中毒", "误食药", "误食毒", "严重出血", "大量出血", "热射病", "中暑")):
        return "如果这种情况正在发生，请现在联系附近的动物急诊或接诊兽医，并按对方的指导尽快就医。可以告诉对方宠物种类、症状和开始时间。"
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
        model = ollama_ai.health_qa(data.question, pet.species, timeout=18)
        if model["ok"]:
            return CompanionOut(answer=model["answer"], source="model")
        guide = everyday_guide(data.question, pet.species)
        if guide:
            return CompanionOut(answer=guide, source="guide")
        return CompanionOut(ok=False, answer="通用问答暂时不可用。你仍可以问我最近的体重、疫苗日期、就诊记录或今天的照护安排。",
                            source="unavailable")
    return CompanionOut(answer=answer, source="records", links=[link])
