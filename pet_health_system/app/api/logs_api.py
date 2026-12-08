from typing import Optional, Union

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_
from sqlalchemy.orm import Session
from datetime import datetime

from app.database import get_db
from app.models.operation_log import OperationLog
from app.models.pet import Pet
from app.models.vaccine_record import VaccineRecord
from app.models.medical_record import MedicalRecord
from app.models.reminder import Reminder
from app.models.user import User
from app.rbac.permission import can_access_medical, check_pet
from app.schemas.consultation import OperationLogOut, OperationLogPage, PetTimelineItemOut
from app.services.vaccine_schedule import is_current_reminder
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/logs", tags=["日志与时间轴"])


@router.get("/operations", response_model=Union[list[OperationLogOut], OperationLogPage])
def get_operation_logs(
    pet_id: int = Query(None, description="宠物ID，不指定则查看全部"),
    action: str = Query(None, description="操作类型"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    include_total: bool = False,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """查询操作日志"""
    # 只有admin可以看所有日志，普通用户只能看自己宠物的
    query = db.query(OperationLog)

    if user.role != "admin":
        # 获取用户的所有宠物ID
        user_pets = db.query(Pet.id).filter(Pet.owner_id == user.id).all()
        user_pet_ids = [p[0] for p in user_pets]
        if user.role == "doctor":
            # 医生可以看接诊的宠物
            doctor_pets = db.query(Pet.id).filter(Pet.doctor_id == user.id).all()
            user_pet_ids.extend([p[0] for p in doctor_pets])
        query = query.filter(OperationLog.pet_id.in_(user_pet_ids))
    if pet_id is not None:
        query = query.filter(OperationLog.pet_id == pet_id)

    if action:
        query = query.filter(OperationLog.action == action)

    # 分页
    total = query.count() if include_total else None
    logs = query.order_by(OperationLog.create_time.desc(), OperationLog.id.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()

    return {"items": logs, "total": total} if include_total else logs


@router.get("/timeline/{pet_id}", response_model=list[PetTimelineItemOut])
def get_pet_timeline(
    pet_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """获取宠物健康时间轴"""
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    check_pet(user, pet)

    timeline = []

    # 1. 疫苗接种记录
    vaccines = db.query(VaccineRecord).filter(VaccineRecord.pet_id == pet_id).all()
    for vac in vaccines:
        next_reminder_text = None
        if vac.next_date:
            next_reminder_text = vac.next_date.isoformat()

        timeline.append(
            PetTimelineItemOut(
                id=vac.id,
                type="vaccination",
                title=f"接种 - {vac.vaccine_name}",
                date=datetime.combine(vac.vaccinate_date, datetime.min.time()),
                source="doctor_record",
                content=f"医院：{vac.hospital or ''}  批号：{vac.batch_no or ''}",
                next_reminder=next_reminder_text,
            )
        )

    # 2. 病历记录
    medicals = db.query(MedicalRecord).filter(MedicalRecord.pet_id == pet_id).all()
    for med in medicals:
        if not can_access_medical(user, med, pet):
            continue
        diagnosis = med.diagnosis or med.symptom or "就诊记录"
        timeline.append(
            PetTimelineItemOut(
                id=med.id,
                type="medical",
                title=f"就诊 - {diagnosis}",
                date=datetime.combine(med.visit_date, datetime.min.time()),
                source="doctor_record",
                content=med.treatment or "",
            )
        )

    # 3. 按日期排序
    timeline.sort(key=lambda x: x.date, reverse=True)

    return timeline


@router.get("/reminders/{pet_id}")
def get_pet_reminders(
    pet_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """获取宠物下一次提醒"""
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    check_pet(user, pet)

    # 查询最近的未读提醒
    next_reminders = (
        db.query(Reminder)
        .filter(
            and_(
                Reminder.pet_id == pet_id,
                Reminder.user_id == user.id,
                Reminder.status == 0,  # 未读
            ),
            is_current_reminder(),
        )
        .order_by(Reminder.remind_date.asc())
        .limit(5)
        .all()
    )

    return {
        "pet_id": pet_id,
        "reminders": [
            {
                "id": r.id,
                "type": r.type,
                "title": r.title,
                "content": r.content,
                "remind_date": r.remind_date.isoformat(),
                "status": r.status,
                "source": r.source,
            }
            for r in next_reminders
        ],
    }
