from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import insert, literal, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models.care import CareCheckin, CareTask, WeightRecord
from app.models.pet import Pet
from app.models.user import User
from app.rbac.permission import check_pet, visible_pet_filter
from app.schemas.care import CareOverview, CarePetOut, CheckinIn, ReviewIn, TaskIn, WeightIn
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/care", tags=["成长与诊后管理"])
CARE_TIMEZONE = ZoneInfo("Asia/Shanghai")


def care_today() -> date:
    return datetime.now(CARE_TIMEZONE).date()


def _pet_access(db: Session, user: User, pet_id: int, *, lock: bool = False) -> Pet:
    pet = check_pet(user, db.get(Pet, pet_id, with_for_update=lock))
    if user.role == "doctor" and pet.doctor_id != user.id:
        raise HTTPException(status_code=403, detail="请先接诊该宠物")
    return pet


def _can_review(db: Session, user: User, task: CareTask) -> bool:
    if user.role != "doctor":
        return False
    if task.doctor_id == user.id:
        return True
    # 医生已通过接诊范围校验，可接手旧版本由管理员开具的任务。
    creator = db.get(User, task.doctor_id) if task.doctor_id is not None else None
    return creator is not None and creator.role == "admin"


@router.get("/pets", response_model=list[CarePetOut])
def care_pets(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pet_filter = Pet.doctor_id == user.id if user.role == "doctor" else visible_pet_filter(user)
    return db.scalars(select(Pet).where(pet_filter).order_by(Pet.id.desc())).all()


@router.get("/{pet_id}", response_model=CareOverview)
def overview(pet_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pet = _pet_access(db, user, pet_id)
    today = care_today()
    weights = db.scalars(
        select(WeightRecord).where(WeightRecord.pet_id == pet_id).order_by(WeightRecord.measured_date)
    ).all()
    tasks = db.scalars(
        select(CareTask)
        .where(CareTask.pet_id == pet_id)
        .options(selectinload(CareTask.checkins))
        .order_by(CareTask.end_date, CareTask.id)
    ).all()
    task_views = []
    for task in tasks:
        active = task.status == "active"
        can_checkin = (
            user.role == "owner"
            and user.id == pet.owner_id
            and active
            and task.start_date <= today <= task.end_date
            and all(checkin.check_date != today for checkin in task.checkins)
        )
        task_views.append(
            {
                "id": task.id,
                "doctor_id": task.doctor_id,
                "kind": task.kind,
                "title": task.title,
                "instruction": task.instruction,
                "start_date": task.start_date,
                "end_date": task.end_date,
                "status": task.status,
                "review_note": task.review_note,
                "reviewed_at": task.reviewed_at.replace(tzinfo=timezone.utc) if task.reviewed_at else None,
                "checkins": task.checkins,
                "expected": (task.end_date - task.start_date).days + 1,
                "overdue": active and task.end_date < today,
                "can_checkin": can_checkin,
                "can_review": active and _can_review(db, user, task),
            }
        )
    return {"today": today, "weights": weights, "tasks": task_views}


@router.post("/{pet_id}/weights")
def add_weight(
    pet_id: int,
    data: WeightIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    pet = _pet_access(db, user, pet_id, lock=True)
    if data.measured_date > care_today() or (pet.birthday and data.measured_date < pet.birthday):
        raise HTTPException(status_code=400, detail="测量日期应在出生日期至今天之间")

    record = WeightRecord(pet_id=pet_id, **data.model_dump())
    db.add(record)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="当天已有体重记录") from exc

    # 锁定读取可见最新提交的记录，即使认证查询已经建立 MySQL 快照。
    latest_weight = db.scalar(
        select(WeightRecord.weight)
        .where(WeightRecord.pet_id == pet_id)
        .order_by(WeightRecord.measured_date.desc())
        .limit(1)
        .with_for_update()
    )
    pet.weight = latest_weight
    db.commit()
    return {"msg": "体重已记录", "id": record.id}


@router.post("/{pet_id}/tasks")
def add_task(
    pet_id: int,
    data: TaskIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if user.role != "doctor":
        raise HTTPException(status_code=403, detail="仅医生可开具任务")
    _pet_access(db, user, pet_id, lock=True)
    if data.end_date < care_today():
        raise HTTPException(status_code=400, detail="任务结束日期不能早于今天")

    task = CareTask(pet_id=pet_id, doctor_id=user.id, **data.model_dump())
    db.add(task)
    db.commit()
    return {"msg": "任务已开具", "id": task.id}


def _task_access(db: Session, user: User, task_id: int) -> tuple[CareTask, Pet]:
    task = db.get(CareTask, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    pet = _pet_access(db, user, task.pet_id, lock=True)
    return task, pet


@router.post("/tasks/{task_id}/checkin")
def checkin(
    task_id: int,
    data: CheckinIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    _, pet = _task_access(db, user, task_id)
    if user.role != "owner" or user.id != pet.owner_id:
        raise HTTPException(status_code=403, detail="仅宠物主人可以打卡")
    today = care_today()

    # 只有任务仍可执行才插入，同日重复打卡由唯一约束拒绝。
    eligible_task = select(CareTask.id, literal(today), literal(data.note)).where(
        CareTask.id == task_id,
        CareTask.status == "active",
        CareTask.start_date <= today,
        CareTask.end_date >= today,
    )
    try:
        result = db.execute(
            insert(CareCheckin).from_select(["task_id", "check_date", "note"], eligible_task)
        )
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="今天已经打卡") from exc

    if result.rowcount == 0:
        raise HTTPException(status_code=400, detail="任务已归档或今天不在任务执行期")
    db.commit()
    return {"msg": "今日打卡成功"}


@router.post("/tasks/{task_id}/review")
def review(
    task_id: int,
    data: ReviewIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task, _ = _task_access(db, user, task_id)
    if not _can_review(db, user, task):
        raise HTTPException(status_code=403, detail="仅任务负责医生可复核")

    result = db.execute(
        update(CareTask)
        .where(CareTask.id == task_id, CareTask.status == "active")
        .values(
            status="reviewed",
            review_note=data.note,
            reviewed_at=datetime.now(timezone.utc).replace(tzinfo=None),
        )
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=409, detail="任务已归档")
    db.commit()
    return {"msg": "已审核归档"}
