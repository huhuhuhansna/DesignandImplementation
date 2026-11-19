import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.config import JWT_EXPIRE_MINUTES, JWT_SECRET
from app.database import get_db
from app.models.user import User

# PBKDF2 参数：迭代次数越高越难暴力破解，10万次在普通笔记本上约50ms
_PBKDF2_ITER = 100_000
_PBKDF2_PREFIX = "pbkdf2_sha256"


def hash_pwd(pwd: str) -> str:
    """密码加随机盐做 PBKDF2，结果存成 pbkdf2_sha256$迭代次数$盐$哈希"""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", pwd.encode("utf-8"), salt.encode(), _PBKDF2_ITER)
    return f"{_PBKDF2_PREFIX}${_PBKDF2_ITER}${salt}${digest.hex()}"


def _legacy_sha256(pwd: str) -> str:
    """老版本 init.sql 里存的是裸 sha256，升级后还要能登录"""
    return hashlib.sha256(pwd.encode("utf-8")).hexdigest()


def verify_pwd(pwd: str, stored: str) -> bool:
    if not stored:
        return False
    if stored.startswith(_PBKDF2_PREFIX + "$"):
        try:
            _, iter_s, salt, expected = stored.split("$", 3)
            digest = hashlib.pbkdf2_hmac(
                "sha256", pwd.encode("utf-8"), salt.encode(), int(iter_s)
            )
            return hmac.compare_digest(digest.hex(), expected)
        except ValueError:
            return False
    # 兼容旧数据
    return hmac.compare_digest(_legacy_sha256(pwd), stored)


def need_rehash(stored: str) -> bool:
    """老格式登录成功后顺手升级成带盐的新格式"""
    return not (stored or "").startswith(_PBKDF2_PREFIX + "$")


def make_token(user: User) -> str:
    payload = {
        "uid": user.id,
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=JWT_EXPIRE_MINUTES),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def parse_token(token: str) -> dict:
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="登录已过期")
    except Exception:
        raise HTTPException(status_code=401, detail="token 无效")


def get_current_user(
    authorization: str = Header(default=""),
    db: Session = Depends(get_db),
) -> User:
    """从请求头 Authorization: Bearer xxx 里取当前登录用户"""
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="未登录")
    data = parse_token(authorization[7:])
    user = db.query(User).filter(User.id == data["uid"]).first()
    if not user or user.enable != 1:
        raise HTTPException(status_code=401, detail="用户不存在或被禁用")
    return user
