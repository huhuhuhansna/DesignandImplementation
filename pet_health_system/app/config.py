import os

from dotenv import load_dotenv

# 从 .env 读配置，没读到就用默认值
# override=False：系统环境变量优先（Docker compose 注入的不会被项目里的 .env 覆盖）
load_dotenv(override=False)

DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
DB_PORT = os.getenv("DB_PORT", "3306")
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "123456")
DB_NAME = os.getenv("DB_NAME", "pet_health_system")

JWT_SECRET = os.getenv("JWT_SECRET", "pethealth_secret")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen:1.8b")
LOCAL_AI_CHAT_URL = os.getenv("LOCAL_AI_CHAT_URL", "")
LOCAL_AI_MODEL = os.getenv("LOCAL_AI_MODEL", "qwen2.5-local")

# 允许的前端地址，逗号分隔；便携版同源访问用不到跨域
CORS_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if o.strip()
]

# 单张宠物照片最多 5MB
MAX_PHOTO_MB = int(os.getenv("MAX_PHOTO_MB", "5"))
MAX_PHOTO_BYTES = MAX_PHOTO_MB * 1024 * 1024

# 测试时可以直接给一个完整连接串覆盖，比如 sqlite:///./test.db
DATABASE_URL = os.getenv("DATABASE_URL") or (
    f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}"
    f"/{DB_NAME}?charset=utf8mb4"
)
