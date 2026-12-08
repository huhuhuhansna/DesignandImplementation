from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.pet import Pet
from app.models.reminder import Reminder
from app.models.user import User
from app.rbac.permission import check_pet, visible_pet_filter
from app.schemas.reminder import ReminderIn, ReminderOut
from app.services.vaccine_schedule import is_current_reminder
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/reminder", tags=["提醒"])

VALID_TYPES = ("vaccine", "checkup", "deworm", "other")


@router.get("", response_model=list[ReminderOut])
def my_reminders(
    status: int = -1,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    q = (
        db.query(Reminder, Pet.name)
        .outerjoin(Pet, Pet.id == Reminder.pet_id)
        .filter(or_(Reminder.status == 1, is_current_reminder()))
    )
    if user.role != "admin":
        q = q.filter(Reminder.user_id == user.id)
    if status in (0, 1):
        q = q.filter(Reminder.status == status)
    rows = q.order_by(Reminder.remind_date.desc(), Reminder.id.desc()).all()
    result = []
    for r, pet_name in rows:
        d = ReminderOut.model_validate(r).model_dump()
        d["pet_name"] = pet_name
        result.append(d)
    return result


# 首页角标用：今天及以前还没读的条数
@router.get("/today")
def today_count(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    due = db.query(Reminder).filter(Reminder.status == 0, Reminder.remind_date <= date.today(), is_current_reminder())
    if user.role != "admin":
        due = due.filter(Reminder.user_id == user.id)
    return {"count": due.count()}


# 可以新建提醒的宠物：按角色可见范围来，避免给别人的宠物建提醒
@router.get("/my-pets")
def reminder_pets(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = db.query(Pet).filter(visible_pet_filter(user)).order_by(Pet.name).all()
    return [{"id": p.id, "name": p.name} for p in rows]


@router.post("")
def add_reminder(data: ReminderIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if data.type not in VALID_TYPES:
        raise HTTPException(status_code=400, detail="提醒类型不正确")
    pet = db.query(Pet).filter(Pet.id == data.pet_id).first()
    check_pet(user, pet)
    if user.role == "owner" and pet.owner_id != user.id:
        raise HTTPException(status_code=403, detail="只能给自己的宠物建提醒")

    r = Reminder(
        pet_id=data.pet_id,
        user_id=user.id if user.role == "owner" else pet.owner_id,
        type=data.type,
        title=data.title,
        content=data.content,
        remind_date=data.remind_date,
        source="manual",
    )
    db.add(r)
    db.commit()
    return {"msg": "添加成功", "id": r.id}


@router.put("/{rid}/read")
def mark_read(rid: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    r = db.query(Reminder).filter(Reminder.id == rid).first()
    if not r:
        raise HTTPException(status_code=404, detail="提醒不存在")
    if user.role != "admin" and r.user_id != user.id:
        raise HTTPException(status_code=403, detail="无权操作")
    r.status = 1
    db.commit()
    return {"msg": "已读"}


@router.put("/read-all")
def read_all(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    unread = db.query(Reminder).filter(Reminder.status == 0, is_current_reminder())
    if user.role != "admin":
        unread = unread.filter(Reminder.user_id == user.id)
    unread.update({"status": 1}, synchronize_session=False)
    db.commit()
    return {"msg": "全部已读"}


@router.delete("/{rid}")
def delete_reminder(rid: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    r = db.query(Reminder).filter(Reminder.id == rid).first()
    if not r:
        raise HTTPException(status_code=404, detail="提醒不存在")
    if user.role != "admin" and r.user_id != user.id:
        raise HTTPException(status_code=403, detail="无权删除")
    db.delete(r)
    db.commit()
    return {"msg": "删除成功"}
