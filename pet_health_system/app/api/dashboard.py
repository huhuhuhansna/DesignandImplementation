from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.medical_record import MedicalRecord
from app.models.pet import Pet
from app.models.reminder import Reminder
from app.models.user import User
from app.models.vaccine_record import VaccineRecord
from app.rbac.permission import visible_pet_filter
from app.services.vaccine_schedule import is_current_reminder
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["统计"])


@router.get("/overview")
def overview(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pet_ids = db.scalars(select(Pet.id).where(visible_pet_filter(user))).all()
    assigned_pet_ids = (
        db.scalars(select(Pet.id).where(Pet.doctor_id == user.id)).all() if user.role == "doctor" else pet_ids
    )

    vac_count = 0
    med_count = 0
    if pet_ids:
        vac_count = db.query(VaccineRecord).filter(VaccineRecord.pet_id.in_(pet_ids)).count()
        med_count = db.query(MedicalRecord).filter(MedicalRecord.pet_id.in_(pet_ids)).count()
    elif user.role == "admin":
        vac_count = db.query(VaccineRecord).count()
        med_count = db.query(MedicalRecord).count()

    unread = db.query(Reminder).filter(Reminder.status == 0, is_current_reminder())
    if user.role != "admin":
        unread = unread.filter(Reminder.user_id == user.id)
    counts = {
        "pet_count": len(pet_ids),
        "vaccine_count": vac_count,
        "medical_count": med_count,
        "unread_count": unread.count(),
    }
    if user.role == "admin":
        counts["user_count"] = db.query(User).count()
    elif user.role == "doctor":
        counts["assigned_pet_count"] = len(assigned_pet_ids)
        counts["assigned_vaccine_count"] = db.query(VaccineRecord).filter(VaccineRecord.pet_id.in_(assigned_pet_ids)).count()
        counts["assigned_medical_count"] = db.query(MedicalRecord).filter(MedicalRecord.pet_id.in_(assigned_pet_ids)).count()
    return counts


# 最近6个月的就诊次数，前端画折线图
@router.get("/medical-trend")
def medical_trend(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    today = date.today()
    my_pets = select(Pet.id).where(visible_pet_filter(user))
    result = []
    for i in range(5, -1, -1):
        y = today.year
        m = today.month - i
        while m <= 0:
            m += 12
            y -= 1
        start = date(y, m, 1)
        end = date(y + 1, 1, 1) if m == 12 else date(y, m + 1, 1)

        q = db.query(MedicalRecord).filter(
            MedicalRecord.visit_date >= start,
            MedicalRecord.visit_date < end,
            MedicalRecord.pet_id.in_(my_pets),
        )
        if user.role == "doctor":
            q = q.filter(MedicalRecord.doctor_id == user.id)

        result.append({"month": f"{y}-{m:02d}", "count": q.count()})
    return result


# 疫苗种类分布，画饼图
@router.get("/vaccine-type")
def vaccine_type(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    my_pets = select(Pet.id).where(visible_pet_filter(user))
    rows = (
        db.query(VaccineRecord.vaccine_name, func.count(VaccineRecord.id))
        .filter(VaccineRecord.pet_id.in_(my_pets))
        .group_by(VaccineRecord.vaccine_name)
        .all()
    )
    return [{"name": r[0], "value": r[1]} for r in rows]


# 宠物种类分布，画柱状图
@router.get("/pet-species")
def pet_species(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    rows = (
        db.query(Pet.species, func.count(Pet.id))
        .filter(visible_pet_filter(user))
        .group_by(Pet.species)
        .all()
    )
    return [{"name": r[0], "value": r[1]} for r in rows]
