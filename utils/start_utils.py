from datetime import datetime, timedelta
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from database.action_data_class import DataInteraction


async def polling_user_free_gens(session: DataInteraction):
    for user in await session.get_users():
        if user.sub:
            if user.sub.days_remain <= 0:
                if user.free_gens < 1:
                    await session.increment_user_value(user.user_id, 'balance', 1 - user.free_gens)
                await session.set_user_value(user.user_id, 'free_gens', 1)
                await session.del_user_sub(user.user_id)
            else:
                sub_rate = await session.get_sub_rate(user.sub.sub_id)
                if user.free_gens < sub_rate.amount:
                    await session.increment_user_value(user.user_id, 'balance', sub_rate.amount - user.free_gens)
                await session.set_user_value(user.user_id, 'free_gens', sub_rate.amount)
                await session.update_user_sub_days(user.user_id, 1)
        else:
            if user.free_gens < 1:
                await session.increment_user_value(user.user_id, 'balance', 1 - user.free_gens)
                await session.set_user_value(user.user_id, 'free_gens', 1)


async def wrapper_today(session: DataInteraction):
    for link in await session.get_deeplinks():
        await session.set_deeplink_value(deeplink_id=link.id, today=0)
    await session.set_static_value(today=0)


async def wrapper_week(session: DataInteraction):
    for link in await session.get_deeplinks():
        await session.set_deeplink_value(deeplink_id=link.id, week=0)
    await session.set_static_value(week=0)


async def wrapper_month(session: DataInteraction):
    await session.set_static_value(month=0)


async def start_schedulers(scheduler: AsyncIOScheduler, session: DataInteraction):
    """Запуск всех планировщиков"""
    # Ежедневный сброс в 00:00

    scheduler.add_job(
        polling_user_free_gens,
        'cron',
        args=[session],
        hour=0,
        minute=0,
        id='polling_user_free_gens'
    )

    scheduler.add_job(
        wrapper_today,
        'cron',
        args=[session],
        hour=0,
        minute=0,
        id='reset_daily_profit'
    )
    scheduler.add_job(
        wrapper_week,
        'cron',
        args=[session],
        day_of_week='mon',
        hour=0,
        minute=0,
        id='reset_weekly_profit'
    )
    scheduler.add_job(
        wrapper_month,
        'cron',
        args=[session],
        day=1,
        hour=0,
        minute=0,
        id='reset_monthly_profit'
    )

