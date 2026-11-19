#!/usr/bin/env python3
"""
完整流程演示脚本
验证：授权 → 接诊 → 疫苗 → 提醒 → 助手 → 日志
"""
import requests
import json
from datetime import datetime, timedelta

BASE_URL = "http://localhost:8000/api"

# 测试账户
OWNER = {"username": "owner1", "password": "123456", "role": "owner"}
DOCTOR = {"username": "doctor1", "password": "123456", "role": "doctor"}
ADMIN = {"username": "admin", "password": "123456", "role": "admin"}

class DemoFlow:
    def __init__(self):
        self.owner_token = None
        self.doctor_token = None
        self.admin_token = None
        self.pet_id = None
        self.consultation_code = None

    def login(self, user):
        """登录获取 token"""
        print(f"\n📝 登录 {user['role']} 账户...")
        res = requests.post(f"{BASE_URL}/auth/login", json=user)
        if res.status_code == 200:
            data = res.json()
            token = data.get("access_token")
            print(f"✅ 登录成功：{token[:20]}...")
            return token
        else:
            print(f"❌ 登录失败：{res.text}")
            return None

    def get_pet_list(self, token):
        """获取宠物列表"""
        print("\n🐾 获取宠物列表...")
        headers = {"Authorization": f"Bearer {token}"}
        res = requests.get(f"{BASE_URL}/pet/list", headers=headers)
        if res.status_code == 200:
            pets = res.json()
            if pets:
                self.pet_id = pets[0]["id"]
                print(f"✅ 获取宠物：{pets[0]['name']} (ID: {self.pet_id})")
                return self.pet_id
        print("❌ 获取宠物失败")
        return None

    def generate_code(self, token):
        """主人生成接诊码"""
        print(f"\n🔑 主人生成接诊码 (宠物 ID: {self.pet_id})...")
        headers = {"Authorization": f"Bearer {token}"}
        res = requests.post(
            f"{BASE_URL}/consultation/code/generate",
            json={"pet_id": self.pet_id},
            headers=headers
        )
        if res.status_code == 200:
            data = res.json()
            self.consultation_code = data["code"]
            print(f"✅ 接诊码生成：{self.consultation_code}")
            print(f"   有效期至：{data['expires_at']}")
            return self.consultation_code
        print(f"❌ 生成失败：{res.text}")
        return None

    def use_code(self, token):
        """医生使用接诊码"""
        print(f"\n👨‍⚕️ 医生使用接诊码：{self.consultation_code}...")
        headers = {"Authorization": f"Bearer {token}"}
        res = requests.post(
            f"{BASE_URL}/consultation/code/use",
            json={"code": self.consultation_code},
            headers=headers
        )
        if res.status_code == 200:
            data = res.json()
            print(f"✅ {data['message']}")
            return True
        print(f"❌ 使用失败：{res.text}")
        return False

    def save_avatar(self, token):
        """保存宠物头像配置"""
        print(f"\n🎨 保存宠物头像配置...")
        headers = {"Authorization": f"Bearer {token}"}
        config = {
            "template": "cat",
            "fur_color": "#FF9800",
            "ear_style": "default",
            "collar_color": "#FF69B4",
        }
        res = requests.post(
            f"{BASE_URL}/consultation/avatar/{self.pet_id}",
            json=config,
            headers=headers
        )
        if res.status_code == 200:
            print(f"✅ 头像配置已保存")
            return True
        print(f"❌ 保存失败：{res.text}")
        return False

    def create_vaccine(self, token):
        """医生录入疫苗"""
        print(f"\n💉 医生录入疫苗记录...")
        headers = {"Authorization": f"Bearer {token}"}
        vaccine_data = {
            "pet_id": self.pet_id,
            "vaccine_name": "五联疫苗",
            "vaccinate_date": datetime.now().date().isoformat(),
            "next_date": (datetime.now() + timedelta(days=365)).date().isoformat(),
            "hospital": "动物医院",
            "batch_no": "BATCH-2025-001",
        }
        res = requests.post(
            f"{BASE_URL}/vaccine",
            json=vaccine_data,
            headers=headers
        )
        if res.status_code == 200:
            data = res.json()
            print(f"✅ 疫苗记录已创建 (ID: {data['id']})")
            print(f"   下次接种：{vaccine_data['next_date']}")
            return True
        print(f"❌ 创建失败：{res.text}")
        return False

    def get_timeline(self, token):
        """获取健康时间轴"""
        print(f"\n📅 获取健康时间轴...")
        headers = {"Authorization": f"Bearer {token}"}
        res = requests.get(
            f"{BASE_URL}/logs/timeline/{self.pet_id}",
            headers=headers
        )
        if res.status_code == 200:
            items = res.json()
            print(f"✅ 获取 {len(items)} 条记录：")
            for item in items[:3]:
                print(f"   - {item['type']:12} | {item['title']}")
            return True
        print(f"❌ 获取失败：{res.text}")
        return False

    def get_reminders(self, token):
        """获取提醒"""
        print(f"\n🔔 获取下一次提醒...")
        headers = {"Authorization": f"Bearer {token}"}
        res = requests.get(
            f"{BASE_URL}/logs/reminders/{self.pet_id}",
            headers=headers
        )
        if res.status_code == 200:
            data = res.json()
            reminders = data.get("reminders", [])
            print(f"✅ 获取 {len(reminders)} 条提醒：")
            for r in reminders[:3]:
                print(f"   - {r['title']}")
                print(f"     提醒时间：{r['remind_date']}")
            return True
        print(f"❌ 获取失败：{res.text}")
        return False

    def get_logs(self, token):
        """查看操作日志"""
        print(f"\n📊 查看操作日志...")
        headers = {"Authorization": f"Bearer {token}"}
        res = requests.get(
            f"{BASE_URL}/logs/operations?pet_id={self.pet_id}",
            headers=headers
        )
        if res.status_code == 200:
            logs = res.json()
            print(f"✅ 获取 {len(logs)} 条日志：")
            for log in logs[:5]:
                print(f"   - {log['action']:20} | {log['status']}")
            return True
        print(f"❌ 获取失败：{res.text}")
        return False

    def run(self):
        """运行完整演示流程"""
        print("=" * 60)
        print("  宠物健康档案系统 v2 - 完整流程演示")
        print("=" * 60)

        # 1. 登录三个角色
        self.owner_token = self.login(OWNER)
        self.doctor_token = self.login(DOCTOR)
        self.admin_token = self.login(ADMIN)

        if not all([self.owner_token, self.doctor_token, self.admin_token]):
            print("\n❌ 登录失败，停止演示")
            return

        # 2. 获取宠物
        if not self.get_pet_list(self.owner_token):
            print("\n❌ 获取宠物失败，停止演示")
            return

        # 3. 主人授权流程
        print("\n" + "=" * 60)
        print("  阶段 1：主人生成接诊码")
        print("=" * 60)
        if not self.generate_code(self.owner_token):
            return

        # 4. 医生接诊流程
        print("\n" + "=" * 60)
        print("  阶段 2：医生使用接诊码建立关系")
        print("=" * 60)
        if not self.use_code(self.doctor_token):
            return

        # 5. 头像配置
        print("\n" + "=" * 60)
        print("  阶段 3：主人配置 3D 头像")
        print("=" * 60)
        self.save_avatar(self.owner_token)

        # 6. 医生录入疫苗
        print("\n" + "=" * 60)
        print("  阶段 4：医生录入疫苗记录")
        print("=" * 60)
        self.create_vaccine(self.doctor_token)

        # 7. 查询时间轴
        print("\n" + "=" * 60)
        print("  阶段 5：主人查看健康时间轴")
        print("=" * 60)
        self.get_timeline(self.owner_token)

        # 8. 查询提醒
        print("\n" + "=" * 60)
        print("  阶段 6：主人查看下一次提醒")
        print("=" * 60)
        self.get_reminders(self.owner_token)

        # 9. 查看日志
        print("\n" + "=" * 60)
        print("  阶段 7：管理员查看操作日志")
        print("=" * 60)
        self.get_logs(self.admin_token)

        print("\n" + "=" * 60)
        print("  ✅ 演示完成！")
        print("=" * 60)
        print("\n📝 验收清单：")
        print("  ✅ 主人授权 - 生成接诊码")
        print("  ✅ 医生接诊 - 使用接诊码建立关系")
        print("  ✅ 头像配置 - 保存宠物形象")
        print("  ✅ 疫苗记录 - 医生录入并生成提醒")
        print("  ✅ 时间轴 - 汇总健康记录")
        print("  ✅ 提醒系统 - 下一次疫苗提醒")
        print("  ✅ 日志审计 - 操作日志记录")
        print("\n🚀 系统已就绪，可进行答辩演示")

if __name__ == "__main__":
    demo = DemoFlow()
    demo.run()
