"""开发环境 SQLite 初始化脚本 —— 建表 + 插入初始用户"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from app.database import Base, engine, SessionLocal
from app import models  # noqa: F401  触发所有模型加载
from app.models.user import User
from app.models.notice import Notice

# 先删旧库（如果存在），干净重来
import os
from app.config import DATABASE_URL

# SQLite 路径处理
if DATABASE_URL.startswith("sqlite"):
    # sqlite:////tmp/pet_health_dev.db → /tmp/pet_health_dev.db
    db_path = DATABASE_URL.replace("sqlite:///", "")
else:
    db_path = os.path.join(os.path.dirname(__file__), "dev.db")

if os.path.exists(db_path):
    os.remove(db_path)
    print(f"🗑️  清理旧 {db_path}")

# 建表
Base.metadata.create_all(bind=engine)
print("✅ 建表完成")

# 插初始数据（密码是裸 sha256，后端 verify_pwd 兼容）
db = SessionLocal()
try:
    db.add_all([
        User(username="admin",    password="240be518fabd2724ddb6f04eeb1da5967448d7e831c08c8fa822809f74c720a9", real_name="系统管理员", phone="13800000000", role="admin",  enable=1),
        User(username="doctor01", password="8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92", real_name="张医生",     phone="13800000001", role="doctor", enable=1),
        User(username="doctor02", password="8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92", real_name="李医生",     phone="13800000002", role="doctor", enable=1),
        User(username="owner01",  password="8d969eef6ecad3c29a3a629280e686cf0c3f5d5a86aff3ca12020c923adc6c92", real_name="王小明",     phone="13900000001", role="owner",  enable=1),
    ])
    db.flush()
    db.add(Notice(title="系统上线公告", content="宠物健康档案与疫苗提醒系统已上线，欢迎各位宠物主人使用。如有问题请联系系统管理员。", publisher_id=1, status=1))
    db.commit()
    print("✅ 初始数据已插入")
    print("")
    print("🧪 测试账号：")
    print("   管理员  admin     / admin123")
    print("   医生    doctor01  / 123456")
    print("   医生    doctor02  / 123456")
    print("   主人    owner01   / 123456")
finally:
    db.close()
