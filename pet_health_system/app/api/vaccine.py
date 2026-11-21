from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.pet import Pet
from app.models.reminder import Reminder
from app.models.user import User
from app.models.vaccine_record import VaccineRecord
from app.rbac.permission import check_pet
from app.schemas.vaccine import VaccineIn, VaccineOut
from app.utils.security import get_current_user
from app.services.consultation_service import OperationService

router = APIRouter(prefix="/api/vaccine", tags=["疫苗记录"])

# 手动提醒提前几天
REMIND_AHEAD_DAYS = 3


def _remove_linked_reminders(db: Session, record_id: int):
    db.query(Reminder).filter(
        Reminder.source_id == record_id,
        Reminder.type == "vaccine",
    ).delete(synchronize_session=False)


def _sync_reminder(db: Session, rec: VaccineRecord, pet: Pet):
    """接种计划改期时清除旧提醒，再按新日期生成提醒。"""
    _remove_linked_reminders(db, rec.id)
    if not rec.next_date:
        return
    db.add(
        Reminder(
            pet_id=pet.id,
            user_id=pet.owner_id,
            type="vaccine",
            title=f"{pet.name} 的 {rec.vaccine_name} 快到期了"[:100],
            content=f"下次接种日期 {rec.next_date}，别忘了。",
            remind_date=rec.next_date - timedelta(days=REMIND_AHEAD_DAYS),
            source="manual",
            source_id=rec.id,
        )
    )


@router.get("/pet/{pet_id}", response_model=list[VaccineOut])
def list_by_pet(pet_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    check_pet(user, pet)
    return (
        db.query(VaccineRecord)
        .filter(VaccineRecord.pet_id == pet_id)
        .order_by(VaccineRecord.vaccinate_date.desc())
        .all()
    )


@router.post("")
def add_record(data: VaccineIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pet = db.query(Pet).filter(Pet.id == data.pet_id).first()
    check_pet(user, pet)
    if user.role == "owner" and pet.owner_id != user.id:
        raise HTTPException(status_code=403, detail="只能给自己宠物登记")

    rec = VaccineRecord(**data.model_dump(), operator_id=user.id)
    db.add(rec)
    db.flush()  # 拿到 rec.id 才能给提醒挂 source_id
    _sync_reminder(db, rec, pet)
    db.commit()

    # 记录操作日志
    OperationService.log(
        db=db,
        user_id=user.id,
        action="vaccine_create",
        resource_type="vaccine_record",
        resource_id=rec.id,
        pet_id=data.pet_id,
        details={
            "vaccine_name": data.vaccine_name,
            "vaccinate_date": data.vaccinate_date.isoformat() if hasattr(data.vaccinate_date, 'isoformat') else str(data.vaccinate_date),
            "next_date": data.next_date.isoformat() if data.next_date and hasattr(data.next_date, 'isoformat') else str(data.next_date),
            "source": "doctor" if user.role == "doctor" else "owner",
        },
    )

    return {"msg": "登记成功", "id": rec.id}


@router.put("/{rec_id}")
def update_record(
    rec_id: int,
    data: VaccineIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    rec = db.query(VaccineRecord).filter(VaccineRecord.id == rec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="记录不存在")
    pet = db.query(Pet).filter(Pet.id == rec.pet_id).first()
    check_pet(user, pet)
    if user.role == "owner" and pet.owner_id != user.id:
        raise HTTPException(status_code=403, detail="无权修改")

    schedule_changed = rec.next_date != data.next_date or rec.vaccine_name != data.vaccine_name
    for k, v in data.model_dump().items():
        if k != "pet_id":  # 不允许把记录挪到别的宠物名下
            setattr(rec, k, v)
    if schedule_changed:
        _sync_reminder(db, rec, pet)
    db.commit()

    # 记录操作日志
    OperationService.log(
        db=db,
        user_id=user.id,
        action="vaccine_update",
        resource_type="vaccine_record",
        resource_id=rec_id,
        pet_id=rec.pet_id,
        details={
            "vaccine_name": data.vaccine_name,
            "next_date": data.next_date.isoformat() if data.next_date and hasattr(data.next_date, 'isoformat') else str(data.next_date),
        },
    )

    return {"msg": "修改成功"}


@router.delete("/{rec_id}")
def delete_record(rec_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rec = db.query(VaccineRecord).filter(VaccineRecord.id == rec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail="记录不存在")
    pet = db.query(Pet).filter(Pet.id == rec.pet_id).first()
    check_pet(user, pet)
    if user.role == "owner" and pet.owner_id != user.id:
        raise HTTPException(status_code=403, detail="无权删除")

    # 记录操作日志
    OperationService.log(
        db=db,
        user_id=user.id,
        action="vaccine_delete",
        resource_type="vaccine_record",
        resource_id=rec_id,
        pet_id=rec.pet_id,
        details={"vaccine_name": rec.vaccine_name},
    )

    # 记录没了，提示这条记录的提醒也一起删
    _remove_linked_reminders(db, rec.id)
    db.delete(rec)
    db.commit()
    return {"msg": "删除成功"}
