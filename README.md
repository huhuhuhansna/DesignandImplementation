# 宠物健康档案与疫苗提醒系统

本科毕业设计项目。后端 FastAPI + MySQL，前端 Vue3 + Element Plus + ECharts，AI 部分调用本地 Ollama（qwen:1.8b），不联外网。

## 目录

```
D:\DesignandImplementation\
├── pet_health_system\     后端
├── pet-front\             前端
├── deploy\portable\       便携版启动脚本（U 盘演示用）
├── Dockerfile
└── docker-compose.yml
```

## 快速开始

1. 导入数据库：`mysql -u root -p < pet_health_system/init.sql`
2. （可选，答辩演示用）导入演示数据：`mysql -u root -p pet_health_system < pet_health_system/demo_data.sql`
3. 启动 Ollama：`ollama serve`，另开窗口 `ollama pull qwen:1.8b`
4. 启动后端：
   ```bash
   cd pet_health_system
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   uvicorn main:app --reload --port 8000
   ```
5. 启动前端：
   ```bash
   cd pet-front
   npm install
   npm run dev
   ```

浏览器打开 http://localhost:5173

## 测试账号

| 账号 | 密码 | 角色 |
| --- | --- | --- |
| admin | admin123 | 系统管理员 |
| doctor01 | 123456 | 宠物医生 |
| doctor02 | 123456 | 宠物医生 |
| owner01 | 123456 | 宠物主人 |
| owner02 | 123456 | 宠物主人（导入演示数据后才有） |

## 功能

- 三种角色：主人管自己的宠物，医生接诊录病历，管理员管账号和公告
- 宠物档案：增删改查、照片上传
- 疫苗登记：下次接种日期自动生成提醒，日期前后校验
- 病历：医生录入，主人可查看，AI 生成摘要并入库
- 提醒中心：手动提醒 + 每日定时扫描（含已过期疫苗）
- 统计看板：4 个数字 + 3 个 ECharts 图表
- 账号管理：管理员建号、改角色、重置密码、启用禁用
- 个人中心：改资料、改密码

## 自动化测试

```bash
cd pet_health_system
venv\Scripts\activate
pytest tests -q
```

用内存外的临时 SQLite 库跑，不会动 MySQL 里的数据。覆盖登录鉴权、角色隔离、增删改查、提醒联动、定时任务去重、统计口径、公告可见性等 49 条用例。

## 文档

- [开发规划](pet_health_system/docs/开发规划.md)
- [部署说明](pet_health_system/docs/部署说明.md)
- [测试用例](pet_health_system/docs/测试用例.md)

## 说明

AI 生成的所有内容都会在末尾附上免责提示，只做科普参考，不能当诊断用。
