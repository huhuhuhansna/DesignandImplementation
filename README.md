# 宠物健康档案与疫苗提醒系统

面向宠物主人、医生和管理员的本科毕业设计。系统提供宠物档案、疫苗与病历记录、自动提醒、诊后护理、宠物陪伴、统计看板和公告。

## 项目结构

| 路径 | 用途 |
| --- | --- |
| [pet-front](pet-front/) | Vue 3、Vite、Element Plus 前端，页面、路由和 API 请求代码位于 `src/` |
| [pet_health_system](pet_health_system/) | FastAPI 和 SQLAlchemy 后端，`main.py` 为入口，`app/` 按接口、模型、权限和服务分层 |
| [pet_health_system/tests](pet_health_system/tests/) | 后端 pytest 测试，使用临时 SQLite |
| [deploy/portable](deploy/portable/) | Windows 答辩初始化、启动和停止脚本 |
| [Dockerfile](Dockerfile) 和 [docker-compose.yml](docker-compose.yml) | 容器构建和部署入口 |

## 运行方式

### Windows 答辩演示

1. 按[便携打包说明](deploy/portable/打包说明.md)准备运行时。首次初始化演示库时运行 `01-初始化数据库.bat`。
2. 在 `pet-front/` 执行 `npm ci` 和 `npm run build:serve`。前端改动后重新构建，产物位于后端的 `frontend_dist/`。
3. 运行 `02-启动系统.bat`，访问 `http://localhost:8000`。演示结束后运行 `03-停止系统.bat`。

已有便携数据库时直接使用启动脚本。后端保持单 worker，避免多个进程重复运行疫苗提醒任务。Ollama 可选，服务不可用时 AI 功能会给出提示。

### 本地开发

在 `pet_health_system/` 创建并激活 Python 虚拟环境，安装 `requirements.txt`，配置开发数据库后执行 `python -m uvicorn main:app --reload --port 8000`。在 `pet-front/` 执行 `npm ci` 和 `npm run dev`，访问 `http://localhost:5173`。跨域来源通过 `CORS_ORIGINS` 配置，环境变量见 [.env.example](.env.example)。

Docker 用户可从 [部署指南](SELF_DEPLOY_GUIDE.md) 进入，按所用 Compose 配置部署。

## 演示数据

[init.sql](pet_health_system/init.sql) 初始化 MySQL 基础表和账号。[demo_data.sql](pet_health_system/demo_data.sql) 用于可重置的演示库，导入前会清理现有业务数据。便携初始化脚本依次执行两份 SQL。

| 账号 | 初始密码 | 可以演示的内容 |
| --- | --- | --- |
| `owner01`、`owner02`、`owner03` | `123456` | 分别有 5、4、4 只宠物，可切换账号查看各自的疫苗、病历与提醒 |
| `doctor01`、`doctor02` | `123456` | 已绑定宠物的接诊记录、疫苗登记和诊后护理 |
| `admin` | `admin123` | 全站统计、用户和公告管理、操作日志及业务记录维护 |

演示库含 13 只宠物、20 条疫苗记录、22 条病历、15 条手动提醒及 6 条公告。日期随导入日变化，疫苗包含当天到期、提前 7 天、提前 8 天和已过期的样例。用 `owner01` 可以在宠物 AI 健康助手中查看芝麻的疫苗和就诊记录，用 `doctor01` 可以为芝麻的复诊病历现场生成摘要。切换到 `doctor02` 可查看可可的预置摘要。栗子可用于演示未绑定医生的档案。

新病历录入、诊后护理任务开具与复核由医生负责。管理员可查看全站业务数据，并保留既有记录维护权限。

## 测试

在 `pet_health_system/` 的虚拟环境中执行 `python -m pytest tests -q`。测试覆盖登录与角色权限、宠物、疫苗、病历、提醒、公告、看板、护理、宠物陪伴和出行功能。前端构建用 `npm run build:serve` 验证，浏览器点验步骤见 [测试指南](TESTING_GUIDE.md)。
