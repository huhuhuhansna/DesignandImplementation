from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.care import CareTask
from app.models.medical_record import MedicalRecord
from app.models.notice import Notice
from app.models.operation_log import OperationLog
from app.models.pet import Pet
from app.models.reminder import Reminder
from app.models.user import User
from app.models.vaccine_record import VaccineRecord
from app.rbac.permission import require_role
from app.schemas.user import (
    ChangePwdIn,
    LoginIn,
    ProfileIn,
    UserAdminOut,
    UserCreate,
    UserOut,
    UserUpdate,
)
from app.utils.security import (
    get_current_user,
    hash_pwd,
    make_token,
    need_rehash,
    verify_pwd,
)

router = APIRouter(prefix="/api/auth", tags=["认证"])

VALID_ROLES = ("owner", "doctor", "admin")


@router.post("/login")
def login(data: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == data.username).first()
    if not user or not verify_pwd(data.password, user.password):
        raise HTTPException(status_code=400, detail="用户名或密码错误")
    if user.enable != 1:
        raise HTTPException(status_code=403, detail="账号已被禁用")

    # 旧版裸 sha256 登录成功后顺手升级成加盐格式
    if need_rehash(user.password):
        user.password = hash_pwd(data.password)
        db.commit()

    return {
        "token": make_token(user),
        "user": {
            "id": user.id,
            "username": user.username,
            "real_name": user.real_name,
            "role": user.role,
        },
    }


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.put("/me")
def update_me(
    data: ProfileIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    user.real_name = data.real_name
    user.phone = data.phone
    db.commit()
    return {"msg": "修改成功"}


@router.put("/password")
def change_password(
    data: ChangePwdIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    if not verify_pwd(data.old_password, user.password):
        raise HTTPException(status_code=400, detail="原密码不正确")
    if data.old_password == data.new_password:
        raise HTTPException(status_code=400, detail="新密码不能和原密码相同")
    user.password = hash_pwd(data.new_password)
    db.commit()
    return {"msg": "密码已修改，请重新登录"}


# 注册只开放给主人，医生和管理员由管理员在后台建
@router.post("/register")
def register(data: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status_code=400, detail="用户名已存在")
    u = User(
        username=data.username,
        password=hash_pwd(data.password),
        real_name=data.real_name,
        phone=data.phone,
        role="owner",
    )
    db.add(u)
    db.commit()
    return {"msg": "注册成功"}


@router.get("/users", response_model=list[UserAdminOut])
def list_users(
    keyword: str = "",
    role: str = "",
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    q = db.query(User)
    if keyword:
        like = f"%{keyword}%"
        q = q.filter(
            (User.username.like(like))
            | (User.real_name.like(like))
            | (User.phone.like(like))
        )
    if role:
        q = q.filter(User.role == role)
    rows = q.order_by(User.id).all()
    return [
        {
            "id": r.id,
            "username": r.username,
            "real_name": r.real_name,
            "role": r.role,
            "phone": r.phone,
            "enable": r.enable,
            "create_time": r.create_time.strftime("%Y-%m-%d %H:%M") if r.create_time else None,
        }
        for r in rows
    ]


# 管理员建账号，比如新来的医生
@router.post("/users")
def create_user(
    data: UserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    if db.query(User).filter(User.username == data.username).first():
        raise HTTPException(status_code=400, detail="用户名已存在")
    if data.role not in VALID_ROLES:
        raise HTTPException(status_code=400, detail="角色不正确")
    u = User(
        username=data.username,
        password=hash_pwd(data.password),
        real_name=data.real_name,
        phone=data.phone,
        role=data.role,
    )
    db.add(u)
    db.commit()
    return {"msg": "创建成功", "id": u.id}


@router.put("/users/{uid}")
def update_user(
    uid: int,
    data: UserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role("admin")),
):
    u = db.query(User).filter(User.id == uid).first()
    if not u:
        raise HTTPException(status_code=404, detail="用户不存在")
    if data.role is not None:
        if data.role not in VALID_ROLES:
            raise HTTPException(status_code=400, detail="角色不正确")
        # 不能把自己降级，否则没人能管系统了
        if u.id == admin.id and data.role != u.role:
            raise HTTPException(status_code=400, detail="不能修改自己的角色")
        u.role = data.role
    if data.enable is not None:
        if u.id == admin.id and data.enable != 1:
            raise HTTPException(status_code=400, detail="不能禁用自己的账号")
        u.enable = 1 if data.enable else 0
    if data.real_name is not None:
        u.real_name = data.real_name
    if data.phone is not None:
        u.phone = data.phone
    if data.password:
        if len(data.password) < 6:
            raise HTTPException(status_code=400, detail="密码至少 6 位")
        u.password = hash_pwd(data.password)
    db.commit()
    return {"msg": "修改成功"}


@router.delete("/users/{uid}")
def delete_user(
    uid: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role("admin")),
):
    u = db.query(User).filter(User.id == uid).first()
    if not u:
        raise HTTPException(status_code=404, detail="用户不存在")
    if u.id == admin.id:
        raise HTTPException(status_code=400, detail="不能删除自己的账号")
    conflict = "账号仍关联业务记录，请停用该账号以保留历史记录"
    related = (
        db.query(Pet.id).filter(or_(Pet.owner_id == uid, Pet.doctor_id == uid)),
        db.query(Notice.id).filter(Notice.publisher_id == uid),
        db.query(MedicalRecord.id).filter(MedicalRecord.doctor_id == uid),
        db.query(VaccineRecord.id).filter(VaccineRecord.operator_id == uid),
        db.query(Reminder.id).filter(Reminder.user_id == uid),
        db.query(CareTask.id).filter(CareTask.doctor_id == uid),
        db.query(OperationLog.id).filter(OperationLog.user_id == uid),
    )
    if any(query.first() for query in related):
        raise HTTPException(status_code=409, detail=conflict)
    try:
        db.delete(u)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail=conflict) from error
    return {"msg": "已删除"}


# 建宠物档案时要选医生，所以登录用户都能拿医生列表
@router.get("/doctors")
def list_doctors(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rows = db.query(User).filter(User.role == "doctor", User.enable == 1).all()
    return [{"id": r.id, "real_name": r.real_name or r.username} for r in rows]
