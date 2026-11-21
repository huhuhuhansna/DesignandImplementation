import secrets
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.consultation import ConsultationCode
from app.models.operation_log import OperationLog
from app.models.pet import Pet
from app.models.user import User
from app.models.vaccine_record import VaccineRecord
from app.models.reminder import Reminder
import json


class ConsultationService:
    """接诊相关服务"""

    @staticmethod
    def generate_code(pet_id: int, db: Session) -> str:
        """生成一次性接诊码"""
        # 检查宠物是否存在
        pet = db.query(Pet).filter(Pet.id == pet_id).first()
        if not pet:
            raise ValueError("宠物不存在")

        # 生成6位数字码
        code = "".join(secrets.choice("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(6))

        # 检查码是否重复
        while db.query(ConsultationCode).filter(ConsultationCode.code == code).first():
            code = "".join(secrets.choice("0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ") for _ in range(6))

        # 创建接诊码，30分钟后过期
        consultation_code = ConsultationCode(
            pet_id=pet_id,
            code=code,
            expires_at=datetime.utcnow() + timedelta(minutes=30),
        )
        db.add(consultation_code)
        db.commit()
        db.refresh(consultation_code)

        # 记录操作日志
        OperationService.log(
            db=db,
            user_id=pet.owner_id,
            action="auth_generate",
            resource_type="consultation_code",
            resource_id=consultation_code.id,
            pet_id=pet_id,
            details={"code": code},
        )

        return code

    @staticmethod
    def use_code(code: str, doctor_id: int, db: Session) -> int:
        """医生使用接诊码建立接诊关系"""
        consultation_code = db.query(ConsultationCode).filter(ConsultationCode.code == code).first()

        if not consultation_code:
            raise ValueError("接诊码不存在")

        if not consultation_code.is_valid():
            reason = (
                "接诊码已使用"
                if consultation_code.used_time or consultation_code.used_by
                else "接诊码已过期"
            )
            OperationService.log(
                db=db,
                user_id=doctor_id,
                action="auth_use",
                resource_type="consultation_code",
                resource_id=consultation_code.id,
                pet_id=consultation_code.pet_id,
                status="failed",
                reason=reason,
            )
            raise ValueError(reason)

        # 获取宠物
        pet = db.query(Pet).filter(Pet.id == consultation_code.pet_id).first()
        if not pet:
            raise ValueError("宠物不存在")

        # 检查是否已有医生（不能覆盖）
        if pet.doctor_id is not None and pet.doctor_id != doctor_id:
            OperationService.log(
                db=db,
                user_id=doctor_id,
                action="auth_use",
                resource_type="consultation_code",
                resource_id=consultation_code.id,
                pet_id=consultation_code.pet_id,
                status="failed",
                reason="宠物已有接诊医生，不可覆盖",
            )
            raise ValueError("宠物已有接诊医生，不可覆盖")

        # 标记接诊码为已使用
        consultation_code.used_by = doctor_id
        consultation_code.used_time = datetime.utcnow()

        # 分配医生
        pet.doctor_id = doctor_id
        pet.doctor_assigned_time = datetime.utcnow()

        db.commit()

        # 记录操作日志
        doctor = db.query(User).filter(User.id == doctor_id).first()
        OperationService.log(
            db=db,
            user_id=doctor_id,
            action="auth_use",
            resource_type="consultation_code",
            resource_id=consultation_code.id,
            pet_id=pet.id,
            details={
                "doctor_name": doctor.real_name or doctor.username,
                "pet_name": pet.name,
            },
        )

        return pet.id


class OperationService:
    """操作日志服务"""

    @staticmethod
    def log(
        db: Session,
        user_id: int,
        action: str,
        resource_type: str,
        resource_id: int = None,
        pet_id: int = None,
        details: dict = None,
        status: str = "success",
        reason: str = None,
    ):
        """记录操作日志"""
        log_entry = OperationLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            pet_id=pet_id,
            details=json.dumps(details or {}),
            status=status,
            reason=reason,
        )
        db.add(log_entry)
        db.commit()
