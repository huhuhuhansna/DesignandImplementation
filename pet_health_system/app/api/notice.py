from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.notice import Notice
from app.models.user import User
from app.rbac.permission import require_role
from app.schemas.notice import NoticeIn, NoticeOut
from app.utils.security import get_current_user

router = APIRouter(prefix="/api/notice", tags=["公告"])


# 普通用户只看已发布的，管理员能看到草稿
@router.get("", response_model=list[NoticeOut])
def notice_list(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    q = db.query(Notice)
    if user.role != "admin":
        q = q.filter(Notice.status == 1)
    return q.order_by(Notice.create_time.desc()).all()


@router.get("/{nid}", response_model=NoticeOut)
def notice_detail(nid: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    n = db.query(Notice).filter(Notice.id == nid).first()
    if not n:
        raise HTTPException(status_code=404, detail="公告不存在")
    if n.status != 1 and user.role != "admin":
        raise HTTPException(status_code=403, detail="公告未发布")
    return n


@router.post("")
def add_notice(data: NoticeIn, db: Session = Depends(get_db), user: User = Depends(require_role("admin"))):
    n = Notice(**data.model_dump(), publisher_id=user.id)
    db.add(n)
    db.commit()
    return {"msg": "发布成功"}


@router.put("/{nid}")
def update_notice(
    nid: int,
    data: NoticeIn,
    db: Session = Depends(get_db),
    _: User = Depends(require_role("admin")),
):
    n = db.query(Notice).filter(Notice.id == nid).first()
    if not n:
        raise HTTPException(status_code=404, detail="公告不存在")
    for k, v in data.model_dump().items():
        if k != "status" or v is not None:
            setattr(n, k, v)
    db.commit()
    return {"msg": "修改成功"}


@router.delete("/{nid}")
def delete_notice(nid: int, db: Session = Depends(get_db), _: User = Depends(require_role("admin"))):
    n = db.query(Notice).filter(Notice.id == nid).first()
    if not n:
        raise HTTPException(status_code=404, detail="公告不存在")
    db.delete(n)
    db.commit()
    return {"msg": "删除成功"}
