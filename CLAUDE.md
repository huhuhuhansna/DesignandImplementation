# 宠物健康档案与疫苗提醒系统

本科毕业设计。答辩演示走 `deploy/portable/`，不依赖任何全局安装。

## MySQL 是便携版，不在 PATH 里

`deploy/portable/mysql/`，没有 Windows 服务，直接敲 `mysql` 会 command not found。用完整路径：

```bash
cd deploy/portable
mysql/bin/mysqld.exe --no-defaults \
  --basedir="D:/DesignandImplementation/deploy/portable/mysql" \
  --datadir="D:/DesignandImplementation/deploy/portable/mysql/data" \
  --port=3306 --console
```

root 密码 `123456`，与 `.env` 的 `DB_PASSWORD` 一致。`02-启动系统.bat` / `03-停止系统.bat` 封装了同一套操作。

## 前端有两种模式，别混

- 开发：`npm run dev`，5173 端口，走 CORS（`CORS_ORIGINS` 配置）
- 演示：`npm run build:serve`，产出到 `pet_health_system/frontend_dist/`，后端同源托管 8000

**改完前端必须重新 build**，`frontend_dist` 不会自动更新，也不入库。答辩只用起一个 8000 端口。

## 定时任务必须单 worker

APScheduler 跑在 uvicorn 进程内。加 `--workers` 会让每个 worker 各跑一份，疫苗提醒重复生成。部署时不要加。

## demo_data.sql 的 id 不要写死

里面的 owner/doctor/pet id 都是 `SET @xxx = (SELECT id FROM ... WHERE username=...)` 取的临时变量。改成硬编码 id 会把宠物挂到 admin 名下——`init.sql` 的插入顺序一变就错。改完 schema 后要重新导入这份演示数据。

## 测试不碰真实数据

```bash
cd pet_health_system
venv\Scripts\activate
pytest tests -q
```

通过 `DATABASE_URL=sqlite:///...` 环境变量指向临时 SQLite（见 `app/config.py`、`tests/conftest.py`），跑完自动清理。

## 密码不是 bug

`init.sql` 里存裸 sha256，仅用于首次导入。登录成功后 `app/utils/security.py` 会自动升级成 PBKDF2 + 随机盐。看到数据库里是 sha256 不用改。

## Ollama 是可选依赖

没启动时 AI 接口返回友好提示而不是 500，这是设计好的降级行为（`app/services/ollama_ai.py`）。不要"修复"成抛异常。
