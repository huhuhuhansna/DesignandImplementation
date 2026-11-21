import logging
from datetime import date, timedelta

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.pet import Pet
from app.models.reminder import Reminder
from app.models.vaccine_record import VaccineRecord

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler(timezone="Asia/Shanghai")

# 提前几天开始提醒
AHEAD_DAYS = 7


def _make_auto_reminder(db: Session, pet: Pet, rec: VaccineRecord, today: date) -> Reminder:
    days = (rec.next_date - today).days
    if days < 0:
        title = f"{pet.name} 的 {rec.vaccine_name} 已过期 {-days} 天"
        content = f"下次接种日期是 {rec.next_date}，已经过期了，尽快带它去打。"
    else:
        title = f"{pet.name} 的 {rec.vaccine_name} 快到期了"
        content = f"下次接种日期 {rec.next_date}，还有 {days} 天，记得安排时间。"
    return Reminder(
        pet_id=pet.id,
        user_id=pet.owner_id,
        type="vaccine",
        title=title[:100],
        content=content,
        remind_date=today,
        source="auto",
        source_id=rec.id,
    )


def scan_vaccine_expire():
    """
    每天扫一遍疫苗记录：
    - 下次接种日期在 7 天内 或 已经过期 的，生成提醒
    - 同一条疫苗记录只保留一条未读的自动提醒，不会天天刷屏
    """
    db: Session = SessionLocal()
    try:
        today = date.today()
        limit = today + timedelta(days=AHEAD_DAYS)

        rows = (
            db.query(VaccineRecord)
            .filter(
                VaccineRecord.next_date.isnot(None),
                VaccineRecord.next_date <= limit,
            )
            .all()
        )

        made = 0
        skipped = 0
        for rec in rows:
            pet = db.query(Pet).filter(Pet.id == rec.pet_id).first()
            if not pet:
                continue

            # 已经有这条记录对应的未读提醒，就不重复生成
            exists = (
                db.query(Reminder)
                .filter(
                    Reminder.source_id == rec.id,
                    Reminder.source == "auto",
                    Reminder.status == 0,
                )
                .first()
            )
            if exists:
                skipped += 1
                continue

            db.add(_make_auto_reminder(db, pet, rec, today))
            made += 1

        db.commit()
        logger.info(
            "[定时任务] 疫苗扫描完成：新增 %s 条，跳过已有提醒 %s 条", made, skipped
        )
        print(f"[定时任务] 疫苗扫描完成，新增提醒 {made} 条，跳过 {skipped} 条")
    except Exception as e:
        db.rollback()
        logger.exception("[定时任务] 疫苗扫描出错: %s", e)
        print("[定时任务] 扫描出错:", e)
    finally:
        db.close()


def clean_old_reminders():
    """已读且超过90天的提醒清掉，表不会越积越大"""
    db: Session = SessionLocal()
    try:
        line = date.today() - timedelta(days=90)
        n = (
            db.query(Reminder)
            .filter(Reminder.status == 1, Reminder.remind_date < line)
            .delete()
        )
        db.commit()
        logger.info("[定时任务] 清理旧提醒 %s 条", n)
        print(f"[定时任务] 清理旧提醒 {n} 条")
    except Exception as e:
        db.rollback()
        logger.exception("[定时任务] 清理出错: %s", e)
        print("[定时任务] 清理出错:", e)
    finally:
        db.close()


def start_scheduler():
    if scheduler.running:
        return
    # 每天早上1点扫疫苗
    scheduler.add_job(
        scan_vaccine_expire,
        "cron",
        hour=1,
        minute=0,
        id="scan_vaccine",
        replace_existing=True,
    )
    # 每周一凌晨2点清理
    scheduler.add_job(
        clean_old_reminders,
        "cron",
        day_of_week="mon",
        hour=2,
        minute=0,
        id="clean_reminder",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("[定时任务] 已启动")
    print("[定时任务] 已启动")
