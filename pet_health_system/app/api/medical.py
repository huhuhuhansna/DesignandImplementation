from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.medical_record import MedicalRecord
from app.models.pet import Pet
from app.models.user import User
from app.rbac.permission import can_access_medical, can_edit_medical, check_pet
from app.schemas.medical import MedicalIn, MedicalOut
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/medical", tags=["病历"])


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
    # 再按病历级别过一遍，医生只能看到自己写的
    return [r for r in rows if can_access_medical(user, r, pet)]


@router.get("/{rec_id}", response_model=MedicalOut)
def detail(rec_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rec = db.query(MedicalRecord).filter(MedicalRecord.id == rec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="病历不存在")
    pet = db.query(Pet).filter(Pet.id == rec.pet_id).first()
    if not can_access_medical(user, rec, pet):
        raise HTTPException(status_code=403, detail="无权查看")
    return rec


# 病历只有医生和管理员能录
@router.post("")
def add_record(data: MedicalIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role not in ("doctor", "admin"):
        raise HTTPException(status_code=403, detail="只有医生能录入病历")
    pet = db.query(Pet).filter(Pet.id == data.pet_id).first()
    check_pet(user, pet)

    rec = MedicalRecord(**data.model_dump(), doctor_id=user.id)
    db.add(rec)
    # 医生第一次给这只宠物看病，把接诊关系绑定上
    if user.role == "doctor" and not pet.doctor_id:
        pet.doctor_id = user.id
    db.commit()
    return {"msg": "录入成功"}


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
