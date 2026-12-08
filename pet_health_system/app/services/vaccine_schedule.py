from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import aliased

from app.models.reminder import Reminder
from app.models.vaccine_record import VaccineRecord


def has_newer_vaccination(record=VaccineRecord):
    """同一宠物同名疫苗按接种日期排序，同日按登记编号排序。"""
    newer = aliased(VaccineRecord)
    return (
        select(newer.id)
        .where(
            newer.pet_id == record.pet_id,
            func.lower(func.trim(newer.vaccine_name)) == func.lower(func.trim(record.vaccine_name)),
            or_(
                newer.vaccinate_date > record.vaccinate_date,
                and_(newer.vaccinate_date == record.vaccinate_date, newer.id > record.id),
            ),
        )
        .correlate(record)
        .exists()
    )


def is_current_reminder():
    """关联计划已被后续接种取代的提醒不参与当前待办。"""
    vaccination = aliased(VaccineRecord)
    replaced = (
        select(vaccination.id)
        .where(
            vaccination.id == Reminder.source_id,
            vaccination.pet_id == Reminder.pet_id,
            has_newer_vaccination(vaccination),
        )
        .correlate(Reminder)
        .exists()
    )
    return or_(Reminder.type != "vaccine", ~replaced)
