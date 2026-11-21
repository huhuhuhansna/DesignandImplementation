from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.medical_record import MedicalRecord
from app.models.pet import Pet
from app.models.user import User
from app.rbac.permission import can_access_medical, can_edit_medical, check_pet
from app.schemas.medical import MedicalIn, MedicalOut
from app.services.consultation_service import OperationService
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/medical", tags=["病历"])


def _with_doctors(db: Session, records: list[MedicalRecord]) -> list[MedicalOut]:
    doctor_ids = {record.doctor_id for record in records if record.doctor_id is not None}
    names = {
        doctor.id: doctor.real_name or doctor.username
        for doctor in db.query(User).filter(User.id.in_(doctor_ids)).all()
    } if doctor_ids else {}
    return [
        MedicalOut.model_validate(record).model_copy(update={"doctor_name": names.get(record.doctor_id)})
        for record in records
    ]


@router.get("/pet/{pet_id}", response_model=list[MedicalOut])
def list_by_pet(pet_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    check_pet(user, pet)
    rows = (
        db.query(MedicalRecord)
        .filter(MedicalRecord.pet_id == pet_id)
        .order_by(MedicalRecord.visit_date.desc(), MedicalRecord.id.desc())
        .all()
    )
    return _with_doctors(db, [record for record in rows if can_access_medical(user, record, pet)])


@router.get("/{rec_id}", response_model=MedicalOut)
def detail(rec_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rec = db.query(MedicalRecord).filter(MedicalRecord.id == rec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="病历不存在")
    pet = db.query(Pet).filter(Pet.id == rec.pet_id).first()
    if not can_access_medical(user, rec, pet):
        raise HTTPException(status_code=403, detail="无权查看")
    return _with_doctors(db, [rec])[0]


# 病历只有医生和管理员能录
@router.post("")
def add_record(data: MedicalIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role not in ("doctor", "admin"):
        raise HTTPException(status_code=403, detail="只有医生能录入病历")
    pet = db.query(Pet).filter(Pet.id == data.pet_id).with_for_update().first()
    check_pet(user, pet)

    rec = MedicalRecord(**data.model_dump(), doctor_id=user.id)
    db.add(rec)
    # 医生第一次给这只宠物看病，把接诊关系绑定上
    if user.role == "doctor" and not pet.doctor_id:
        pet.doctor_id = user.id
        pet.doctor_assigned_time = datetime.now(timezone.utc).replace(tzinfo=None)
    db.flush()
    OperationService.log(db, user.id, "medical_create", "medical_record", rec.id, pet.id)
    return {"msg": "录入成功", "id": rec.id}


@router.put("/{rec_id}")
def update_record(
    rec_id: int,
    data: MedicalIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rec = db.query(MedicalRecord).filter(MedicalRecord.id == rec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="病历不存在")
    if not can_edit_medical(user, rec):
        raise HTTPException(status_code=403, detail="只能修改自己写的病历")

    summary_fields = ("visit_date", "symptom", "diagnosis", "treatment", "medicine")
    if any(getattr(rec, name) != getattr(data, name) for name in summary_fields):
        rec.ai_summary = None
    for k, v in data.model_dump().items():
        if k != "pet_id":
            setattr(rec, k, v)
    db.commit()
    return {"msg": "修改成功"}


@router.delete("/{rec_id}")
def delete_record(rec_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rec = db.query(MedicalRecord).filter(MedicalRecord.id == rec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="病历不存在")
    if not can_edit_medical(user, rec):
        raise HTTPException(status_code=403, detail="无权删除")
    db.delete(rec)
    db.commit()
    return {"msg": "删除成功"}
