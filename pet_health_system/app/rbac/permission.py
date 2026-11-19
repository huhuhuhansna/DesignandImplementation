from fastapi import Depends, HTTPException
from sqlalchemy import false, or_

from app.models.medical_record import MedicalRecord
from app.models.pet import Pet
from app.models.user import User
from app.utils.security import get_current_user


def require_role(*roles):
    """用法: Depends(require_role("admin"))"""

    def checker(user: User = Depends(get_current_user)):
        if user.role not in roles:
            raise HTTPException(status_code=403, detail="没有权限")
        return user

    return checker


def visible_pet_filter(user: User):
    """
    宠物可见范围的统一条件，列表和统计都用它：
    管理员全部；主人只看自己名下；医生看接诊的 + 还没分配医生的。
    """
    if user.role == "admin":
        return True
    if user.role == "owner":
        return Pet.owner_id == user.id
    if user.role == "doctor":
        return or_(Pet.doctor_id == user.id, Pet.doctor_id.is_(None))
    return false()


def can_access_pet(user: User, pet: Pet) -> bool:
    """
    数据隔离的核心判断：
    管理员全部；主人只能看自己名下的；医生只能看分配给他接诊的
    """
    if user.role == "admin":
        return True
    if user.role == "owner":
        return pet.owner_id == user.id
    if user.role == "doctor":
        # 还没指定医生的时候，医生可以接诊（后面录病历时会绑定）
        return pet.doctor_id is None or pet.doctor_id == user.id
    return False


def check_pet(user: User, pet: Pet) -> Pet:
    if pet is None:
        raise HTTPException(status_code=404, detail="宠物不存在")
    if not can_access_pet(user, pet):
        raise HTTPException(status_code=403, detail="无权访问该宠物")
    return pet


def can_access_medical(user: User, record: MedicalRecord, pet: Pet) -> bool:
    """病历可见性：主人看自己宠物的，医生看自己写的或者接诊宠物的"""
    if user.role == "admin":
        return True
    if user.role == "owner":
        return pet.owner_id == user.id
    if user.role == "doctor":
        return record.doctor_id == user.id or pet.doctor_id == user.id
    return False


def can_edit_medical(user: User, record: MedicalRecord) -> bool:
    """病历的写权限：管理员都行，医生只能改自己写的"""
    if user.role == "admin":
        return True
    if user.role == "doctor":
        return record.doctor_id == user.id
    return False
