from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.pet import Pet
from app.models.avatar import PetAvatarConfig
from app.models.user import User
from app.rbac.permission import check_pet
from app.schemas.consultation import (
    ConsultationCodeGenIn,
    ConsultationCodeOut,
    ConsultationCodeUseIn,
    AvatarConfigIn,
    AvatarConfigOut,
    OperationLogOut,
)
from app.services.consultation_service import ConsultationService, OperationService
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/consultation", tags=["接诊与授权"])


# ===== 接诊码相关 =====


@router.post("/code/generate", response_model=ConsultationCodeOut)
def generate_consultation_code(
    data: ConsultationCodeGenIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """主人生成一次性接诊码"""
    pet = db.query(Pet).filter(Pet.id == data.pet_id).first()
    if not pet:
        raise HTTPException(status_code=404, detail="宠物不存在")

    # 只有所有者能生成接诊码
    if pet.owner_id != user.id:
        raise HTTPException(status_code=403, detail="无权操作")

    try:
        code = ConsultationService.generate_code(data.pet_id, db)
        # 获取刚创建的接诊码
        from app.models.consultation import ConsultationCode
        consultation_code = (
            db.query(ConsultationCode).filter(ConsultationCode.code == code).first()
        )
        return ConsultationCodeOut(
            id=consultation_code.id,
            code=consultation_code.code,
            pet_id=consultation_code.pet_id,
            expires_at=consultation_code.expires_at,
            is_valid=consultation_code.is_valid(),
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/code/use")
def use_consultation_code(
    data: ConsultationCodeUseIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """医生使用接诊码"""
    if user.role != "doctor":
        raise HTTPException(status_code=403, detail="只有医生可以使用接诊码")

    try:
        pet_id = ConsultationService.use_code(data.code, user.id, db)
        pet = db.query(Pet).filter(Pet.id == pet_id).first()
        return {
            "ok": True,
            "message": f"已建立接诊关系：{pet.name}",
            "pet_id": pet_id,
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ===== 头像配置相关 =====


@router.get("/avatar/{pet_id}", response_model=AvatarConfigOut)
def get_avatar_config(
    pet_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """获取宠物头像配置"""
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    check_pet(user, pet)

    config = db.query(PetAvatarConfig).filter(PetAvatarConfig.pet_id == pet_id).first()
    return _avatar_view(pet, config)


AVATAR_TEMPLATES = {"猫": "cat", "狗": "dog", "兔": "rabbit"}


def _avatar_view(pet: Pet, config: Optional[PetAvatarConfig]) -> AvatarConfigOut:
    if config:
        return AvatarConfigOut.model_validate(config).model_copy(update={"photo_path": pet.photo})
    return AvatarConfigOut(
        id=0, pet_id=pet.id, template=AVATAR_TEMPLATES.get(pet.species, "default"),
        photo_path=pet.photo, fur_color="default", ear_style="default", collar_color="default",
        update_time=pet.create_time,
    )


@router.post("/avatar/{pet_id}", response_model=AvatarConfigOut)
def save_avatar_config(
    pet_id: int,
    data: AvatarConfigIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """保存宠物头像配置"""
    pet = db.query(Pet).filter(Pet.id == pet_id).first()
    check_pet(user, pet)
    if user.id != pet.owner_id and user.role != "admin":
        raise HTTPException(403, "只有主人可以装扮自己的宠物")

    config = db.query(PetAvatarConfig).filter(PetAvatarConfig.pet_id == pet_id).first()
    if not config:
        config = PetAvatarConfig(pet_id=pet_id)
        db.add(config)

    config.template = data.template
    config.photo_path = pet.photo
    config.fur_color = data.fur_color
    config.ear_style = data.ear_style
    config.collar_color = data.collar_color

    db.commit()
    db.refresh(config)

    # 记录操作日志
    OperationService.log(
        db=db,
        user_id=user.id,
        action="avatar_update",
        resource_type="pet_avatar",
        resource_id=config.id,
        pet_id=pet_id,
        details={
            "template": data.template,
            "fur_color": data.fur_color,
            "ear_style": data.ear_style,
            "collar_color": data.collar_color,
        },
    )

    return _avatar_view(pet, config)
