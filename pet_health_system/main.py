import logging
import os
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import models  # noqa: F401  建表前先把模型都加载进来
from app.api import care, outing
from app.config import CORS_ORIGINS
from app.database import Base, engine
from app.api import auth, pet, vaccine, medical, reminder, ai_service, dashboard, notice, consultation_api, logs_api
from app.services.task_scheduler import start_scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

# 第一次启动时自动建表，表结构跟 models 里写的一致
Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动的时候把定时任务拉起来
    start_scheduler()
    logger.info("后端启动完成")
    yield


app = FastAPI(title="宠物健康档案与疫苗提醒系统", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    """健康检查端点：平台托管/负载均衡器用这个判断服务是否活着。"""
    return {"status": "ok"}


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """没预料到的异常统一记日志，前端拿到的还是一句人话"""
    logger.exception("未处理异常 %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "服务器内部错误，请稍后重试"})


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError):
    return JSONResponse(status_code=400, content={"detail": str(exc)})


# 宠物照片放 static/photos 下面
os.makedirs("static/photos", exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

app.include_router(care.router)
app.include_router(outing.router)
app.include_router(auth.router)
app.include_router(pet.router)
app.include_router(vaccine.router)
app.include_router(medical.router)
app.include_router(reminder.router)
app.include_router(ai_service.router)
app.include_router(dashboard.router)
app.include_router(notice.router)
app.include_router(consultation_api.router)
app.include_router(logs_api.router)


# 打包部署时，前端 build 出来的 dist 放到 frontend_dist 目录，
# 后端顺手一起托管，演示的时候就只用起一个服务
FRONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend_dist")
HAS_FRONT = os.path.isdir(FRONT_DIR)

if HAS_FRONT:
    app.mount("/assets", StaticFiles(directory=os.path.join(FRONT_DIR, "assets")), name="assets")


@app.get("/")
def index():
    if HAS_FRONT:
        return FileResponse(os.path.join(FRONT_DIR, "index.html"))
    return {"msg": "pet health system running"}


if HAS_FRONT:
    # 前端用 history 路由，刷新子页面要回 index.html
    @app.get("/{full_path:path}")
    def spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="接口不存在")
        file = os.path.join(FRONT_DIR, full_path)
        if full_path and os.path.isfile(file):
            return FileResponse(file)
        return FileResponse(os.path.join(FRONT_DIR, "index.html"))
