from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.medical_record import MedicalRecord
from app.models.pet import Pet
from app.models.user import User
from app.models.vaccine_record import VaccineRecord
from app.rbac.permission import can_access_medical, check_pet
from app.schemas.ai import AskIn, CompanionIn, CompanionOut, SummaryIn, VaccineAdviceIn
from app.services import companion, ollama_ai
from app.api.care import care_today
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/ai", tags=["AI辅助"])


# 病历摘要：拼成文本发给本地模型，结果写回数据库
@router.post("/summary")
def summary(data: SummaryIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rec = db.query(MedicalRecord).filter(MedicalRecord.id == data.record_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="病历不存在")
    pet = db.query(Pet).filter(Pet.id == rec.pet_id).first()
    if not can_access_medical(user, rec, pet):
        raise HTTPException(status_code=403, detail="无权访问")

    text = (
        f"宠物:{pet.name} 种类:{pet.species} 品种:{pet.breed or '未知'}\n"
        f"就诊日期:{rec.visit_date}\n"
        f"症状:{rec.symptom or ''}\n"
        f"诊断:{rec.diagnosis or ''}\n"
        f"治疗:{rec.treatment or ''}\n"
        f"用药:{rec.medicine or ''}"
    )
    result = ollama_ai.medical_summary(text)
    if result["ok"]:
        rec.ai_summary = result["answer"]
        db.commit()
    return result


# 健康问答：只聊养护常识，不做诊断
@router.post("/ask")
def ask(data: AskIn, user: User = Depends(get_current_user)):
    if not data.question.strip():
        raise HTTPException(status_code=400, detail="问题不能为空")
    if len(data.question) > 500:
        raise HTTPException(status_code=400, detail="问题太长，最多500字")
    species = data.pet_type or "猫"
    if urgent := companion.urgent_guide(data.question):
        return {"ok": True, "answer": urgent}
    if not data.history and (guide := companion.dog_food_change_guide(data.question)):
        return {"ok": True, "answer": guide}
    result = ollama_ai.health_qa(data.question, species, history=data.history)
    if not result["ok"] and (guide := companion.everyday_guide(data.question, species)):
        return {"ok": True, "answer": guide}
    return result


@router.post("/companion", response_model=CompanionOut)
def ask_companion(data: CompanionIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pet = check_pet(user, db.get(Pet, data.pet_id))
    if user.role != "owner" or pet.owner_id != user.id:
        raise HTTPException(status_code=403, detail="请为自己的宠物提问")
    return companion.respond(data, pet, db, care_today())


# 疫苗养护建议：把这只宠物打过的疫苗给模型参考
@router.post("/vaccine-advice")
def vaccine_advice(
    data: VaccineAdviceIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    pet = db.query(Pet).filter(Pet.id == data.pet_id).first()
    check_pet(user, pet)

    records = (
        db.query(VaccineRecord)
        .filter(VaccineRecord.pet_id == pet.id)
        .order_by(VaccineRecord.vaccinate_date.desc())
        .limit(10)
        .all()
    )
    if data.vaccine_name:
        history = data.vaccine_name
    elif records:
        history = "；".join(f"{r.vaccine_name}({r.vaccinate_date})" for r in records)
    else:
        history = "暂无接种记录"

    return ollama_ai.vaccine_advice(pet.species, pet.breed or "未知", history)
