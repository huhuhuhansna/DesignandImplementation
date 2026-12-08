import os
import uuid
from collections import defaultdict
from datetime import date

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy import case, func, or_
from sqlalchemy.orm import Session

from app.config import MAX_PHOTO_BYTES, MAX_PHOTO_MB
from app.database import get_db
from app.models.care import WeightRecord
from app.models.pet import Pet
from app.models.user import User
from app.models.vaccine_record import VaccineRecord
from app.rbac.permission import check_pet, visible_pet_filter
from app.schemas.pet import PetIn, PetOut
from app.services.vaccine_schedule import has_newer_vaccination
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/pet", tags=["宠物档案"])

PHOTO_DIR = os.path.join("static", "photos")
ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".gif"}
# 常见图片的文件头，防止改后缀名上传
IMAGE_SIGNATURES = (
    b"\xff\xd8\xff",  # jpg
    b"\x89PNG\r\n\x1a\n",  # png
    b"GIF87a",
    b"GIF89a",
)


def _doctor_names(db: Session) -> dict:
    return {u.id: (u.real_name or u.username) for u in db.query(User).all()}


def _vaccine_info(db: Session, pet_ids: list[int]) -> dict:
    if not pet_ids:
        return {}
    rows = (
        db.query(VaccineRecord.pet_id, func.count(VaccineRecord.id))
        .filter(VaccineRecord.pet_id.in_(pet_ids))
        .group_by(VaccineRecord.pet_id)
    )
    summary = {pet_id: {"count": count, "next_date": None} for pet_id, count in rows}
    today = date.today()
    due_date = VaccineRecord.next_date
    schedule = (
        db.query(
            VaccineRecord.pet_id,
            func.min(case((due_date >= today, due_date))),
            func.max(case((due_date < today, due_date))),
        )
        .filter(VaccineRecord.pet_id.in_(pet_ids), ~has_newer_vaccination())
        .group_by(VaccineRecord.pet_id)
    )
    for pet_id, upcoming, overdue in schedule:
        if next_date := upcoming or overdue:
            summary[pet_id]["next_date"] = next_date.isoformat()
    return summary


def _to_out(pet: Pet, names: dict, vac_info: dict = None, *, weight_tracked: bool = False) -> dict:
    d = PetOut.model_validate(pet).model_dump()
    d["doctor_name"] = names.get(pet.doctor_id)
    d["owner_name"] = names.get(pet.owner_id)
    d["weight_tracked"] = weight_tracked
    if vac_info and pet.id in vac_info:
        d["vaccine_count"] = vac_info[pet.id]["count"]
        d["next_vaccine_date"] = vac_info[pet.id]["next_date"]
    else:
        d["vaccine_count"] = 0
        d["next_vaccine_date"] = None
    return d


@router.get("", response_model=list[PetOut])
def pet_list(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(Pet).filter(visible_pet_filter(user))
    pets = q.order_by(Pet.id.desc()).all()
    names = _doctor_names(db)

    # 批量查询疫苗记录，避免 N+1
    pet_ids = [p.id for p in pets]
    vac_info = _vaccine_info(db, pet_ids)
    tracked_pet_ids = set()
    if pet_ids:
        tracked_pet_ids = {
            pet_id
            for (pet_id,) in db.query(WeightRecord.pet_id)
            .filter(WeightRecord.pet_id.in_(pet_ids))
            .distinct()
        }

    return [_to_out(p, names, vac_info, weight_tracked=p.id in tracked_pet_ids) for p in pets]


@router.get("/{pet_id}", response_model=PetOut)
def pet_detail(pet_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    pet = check_pet(user, pet)

    vac_info = _vaccine_info(db, [pet_id])
    weight_tracked = db.query(WeightRecord.id).filter(WeightRecord.pet_id == pet_id).first() is not None
    return _to_out(pet, _doctor_names(db), vac_info, weight_tracked=weight_tracked)


@router.post("")
def pet_add(data: PetIn, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role == "doctor":
        raise HTTPException(status_code=403, detail="医生不能新建宠物档案")
    pet = Pet(**data.model_dump())
    # 管理员帮别人建档时也归 admin 名下，避免 owner_id 为空
    pet.owner_id = user.id
    db.add(pet)
    db.commit()
    db.refresh(pet)
    return {"msg": "添加成功", "id": pet.id}


@router.put("/{pet_id}")
def pet_update(
    pet_id: int,
    data: PetIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    pet = db.get(Pet, pet_id, with_for_update=True)
    check_pet(user, pet)
    if user.role == "owner" and pet.owner_id != user.id:
        raise HTTPException(status_code=403, detail="无权修改")
    fields = data.model_dump()
    tracked = db.query(WeightRecord.id).filter(WeightRecord.pet_id == pet_id).with_for_update().first()
    if tracked:
        fields.pop("weight")
    for k, v in fields.items():
        setattr(pet, k, v)
    db.commit()
    return {"msg": "修改成功"}


@router.delete("/{pet_id}")
def pet_delete(pet_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    check_pet(user, pet)
    if user.role == "doctor":
        raise HTTPException(status_code=403, detail="医生不能删除档案")

    # 先记下照片路径，记录删完再把文件清掉
    photo = pet.photo
    db.delete(pet)
    db.commit()
    if photo and photo.startswith("/static/photos/"):
        fname = os.path.basename(photo)
        path = os.path.join(PHOTO_DIR, fname)
        if os.path.isfile(path):
            try:
                os.remove(path)
            except OSError:
                pass
    return {"msg": "删除成功"}


@router.post("/{pet_id}/photo")
async def upload_photo(
    pet_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    check_pet(user, pet)

    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(status_code=400, detail="只支持 jpg / png / gif")

    content = await file.read()
    if len(content) > MAX_PHOTO_BYTES:
        raise HTTPException(status_code=400, detail=f"图片不能超过 {MAX_PHOTO_MB}MB")
    if not content:
        raise HTTPException(status_code=400, detail="文件是空的")
    if not content.startswith(IMAGE_SIGNATURES):
        raise HTTPException(status_code=400, detail="文件内容不是有效图片")

    os.makedirs(PHOTO_DIR, exist_ok=True)
    # 用 uuid 做文件名，避免同名覆盖
    fname = f"{uuid.uuid4().hex}{ext}"
    path = os.path.join(PHOTO_DIR, fname)
    with open(path, "wb") as f:
        f.write(content)

    # 换新图时把旧文件删掉，别让 static 目录越积越大
    old = pet.photo
    pet.photo = f"/static/photos/{fname}"
    db.commit()
    if old and old.startswith("/static/photos/"):
        old_path = os.path.join(PHOTO_DIR, os.path.basename(old))
        if os.path.isfile(old_path):
            try:
                os.remove(old_path)
            except OSError:
                pass
    return {"msg": "上传成功", "photo": pet.photo}
