import datetime

from sqlalchemy import select, insert, update, column, text, delete
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from database.model import (UsersTable, DeeplinksTable, OneTimeLinksIdsTable, AdminsTable,
                            RequestsRateTable, SubsRateTable, StaticTable, UserSubTable,
                            OpTable, OpSettingsTable, SponsorsTable, ViewsTable,
                            TasksTable, TasksSettingsTable)


async def setup_tables(sessions: async_sessionmaker):
    async with sessions() as session:
        if not await session.scalar(select(StaticTable)):
            await session.execute(insert(StaticTable))
        if not await session.scalar(select(OpSettingsTable)):
            await session.execute(insert(OpSettingsTable))
        if not await session.scalar(select(TasksSettingsTable)):
            await session.execute(insert(TasksSettingsTable))
        await session.commit()


class DataInteraction():
    def __init__(self, session: async_sessionmaker):
        self._sessions = session

    async def check_user(self, user_id: int) -> bool:
        async with self._sessions() as session:
            result = await session.scalar(select(UsersTable).where(UsersTable.user_id == user_id))
        return True if result else False

    async def add_user(self, user_id: int, username: str, name: str, premium: bool, referral: int | None = None, link: str | None = None):
        if await self.check_user(user_id):
            return
        async with self._sessions() as session:
            await session.execute(insert(UsersTable).values(
                user_id=user_id,
                username=username,
                name=name,
                premium=premium,
                referral=referral,
                join=link
            ))
            await session.commit()

    async def add_refs(self, user_id: int):
        async with self._sessions() as session:
            await session.execute(update(UsersTable).where(UsersTable.user_id == user_id).values(
                refs=UsersTable.refs + 1
            ))
            await session.commit()

    async def add_user_sub(self, user_id: int, sub_id: int, days_remain: int):
        async with self._sessions() as session:
            await session.execute(insert(UsersTable).values(
                user_id=user_id,
                sub_id=sub_id,
                days_remain=days_remain
            ))
            await session.commit()

    async def add_entry(self, link: str):
        async with self._sessions() as session:
            await session.execute(update(DeeplinksTable).where(DeeplinksTable.link == link).values(
                entry=DeeplinksTable.entry+1
            ))
            await session.commit()

    async def add_deeplink(self, link: str, name: str, divider: float = None):
        async with self._sessions() as session:
            await session.execute(insert(DeeplinksTable).values(
                link=link,
                name=name,
                divider=divider
            ))
            await session.commit()

    async def add_link(self, link: str):
        async with self._sessions() as session:
            await session.execute(insert(OneTimeLinksIdsTable).values(
                link=link
            ))
            await session.commit()

    async def add_admin(self, user_id: int, name: str):
        async with self._sessions() as session:
            await session.execute(insert(AdminsTable).values(
                user_id=user_id,
                name=name
            ))
            await session.commit()

    async def add_sponsor(self, user_id: int):
        async with self._sessions() as session:
            await session.execute(insert(SponsorsTable).values(
                user_id=user_id
            ))
            await session.commit()

    async def add_request_rate(self, amount: int, cost: int):
        async with self._sessions() as session:
            await session.execute(insert(RequestsRateTable).values(
                amount=amount,
                cost=cost
            ))
            await session.commit()

    async def add_sub_rate(self, amount: int, cost: int, period: int):
        async with self._sessions() as session:
            await session.execute(insert(SubsRateTable).values(
                amount=amount,
                cost=cost,
                period=period
            ))
            await session.commit()

    async def add_income(self, income: int):
        async with self._sessions() as session:
            await session.execute(update(StaticTable).values(
                total=StaticTable.total + income,
                today=StaticTable.today + income,
                week=StaticTable.week + income,
                month=StaticTable.month + income
            ))
            await session.commit()

    async def add_op(self, chat_id: int, name: str, link: str):
        async with self._sessions() as session:
            await session.execute(insert(OpTable).values(
                chat_id=chat_id,
                name=name,
                link=link
            ))
            await session.commit()

    async def add_task(self, chat_id: int, name: str, link: str):
        async with self._sessions() as session:
            await session.execute(insert(TasksTable).values(
                chat_id=chat_id,
                name=name,
                link=link
            ))
            await session.commit()

    async def add_views(self, msg_id: int, chat_id: int, limit: int | None, text: str | None, url: str | None):
        async with self._sessions() as session:
            await session.execute(insert(ViewsTable).values(
                msg_id=msg_id,
                chat_id=chat_id,
                text=text,
                url=url,
                limit=limit
            ))
            await session.commit()

    async def get_views(self):
        async with self._sessions() as session:
            result = await session.scalars(select(ViewsTable))
        return result.fetchall()

    async def get_statistics(self):
        async with self._sessions() as session:
            result = await session.scalar(select(StaticTable))
        return result

    async def get_op_settings(self):
        async with self._sessions() as session:
            result = await session.scalar(select(OpSettingsTable))
        return result

    async def get_tasks_settings(self):
        async with self._sessions() as session:
            result = await session.scalar(select(TasksSettingsTable))
        return result

    async def get_op(self):
        async with self._sessions() as session:
            result = await session.scalars(select(OpTable))
        return result.fetchall()

    async def get_op_by_chat_id(self, chat_id: int):
        async with self._sessions() as session:
            result = await session.scalar(select(OpTable).where(OpTable.chat_id == chat_id))
        return result

    async def get_tasks(self):
        async with self._sessions() as session:
            result = await session.scalars(select(TasksTable))
        return result.fetchall()

    async def get_task_by_chat_id(self, chat_id: int):
        async with self._sessions() as session:
            result = await session.scalar(select(TasksTable).where(TasksTable.chat_id == chat_id))
        return result

    async def get_request_rates(self):
        async with self._sessions() as session:
            result = await session.scalars(select(RequestsRateTable))
        return result.fetchall()

    async def get_request_rate(self, id: int):
        async with self._sessions() as session:
            result = await session.scalar(select(RequestsRateTable).where(RequestsRateTable.id == id))
        return result

    async def get_sub_rates(self):
        async with self._sessions() as session:
            result = await session.scalars(select(SubsRateTable))
        return result.fetchall()

    async def get_sub_rate(self, id: int):
        async with self._sessions() as session:
            result = await session.scalar(select(SubsRateTable).where(SubsRateTable.id == id))
        return result

    async def get_users(self):
        async with self._sessions() as session:
            result = await session.scalars(select(UsersTable))
        return result.fetchall()

    async def get_user(self, user_id: int):
        async with self._sessions() as session:
            result = await session.scalar(select(UsersTable).where(UsersTable.user_id == user_id))
        return result

    async def get_user_by_username(self, username: str):
        async with self._sessions() as session:
            result = await session.scalar(select(UsersTable).where(UsersTable.username == username))
        return result

    async def get_links(self):
        async with self._sessions() as session:
            result = await session.scalars(select(OneTimeLinksIdsTable))
        return result.fetchall()

    async def get_admins(self):
        async with self._sessions() as session:
            result = await session.scalars(select(AdminsTable))
        return result.fetchall()

    async def get_sponsors(self):
        async with self._sessions() as session:
            result = await session.scalars(select(SponsorsTable))
        return result.fetchall()

    async def get_deeplinks(self):
        async with self._sessions() as session:
            result = await session.scalars(select(DeeplinksTable))
        return result.fetchall()

    async def get_deeplink(self, id: int):
        async with self._sessions() as session:
            result = await session.scalar(select(DeeplinksTable).where(DeeplinksTable.id == id))
        return result

    async def get_deeplink_by_name(self, link: str):
        async with self._sessions() as session:
            result = await session.scalar(select(DeeplinksTable).where(DeeplinksTable.link == link))
        return result

    async def increment_user_value(self, user_id: int, column: str, value: any):
        async with self._sessions() as session:
            await session.execute(update(UsersTable).where(UsersTable.user_id == user_id).values(
                {
                    column: getattr(UsersTable, column) + value
                }
            ))
            await session.commit()

    async def set_user_value(self, user_id: int, column: str, value: any):
        async with self._sessions() as session:
            await session.execute(update(UsersTable).where(UsersTable.user_id == user_id).values(
                {
                    column: value
                }
            ))
            await session.commit()

    async def set_static_value(self, **kwargs):
        async with self._sessions() as session:
            await session.execute(update(StaticTable).values(
                kwargs
            ))
            await session.commit()

    async def increment_static_value(self, column: str, value: any):
        async with self._sessions() as session:
            await session.execute(update(StaticTable).values(
                {
                    column: getattr(StaticTable, column) + value
                }
            ))
            await session.commit()

    async def increment_deeplink_value(self, link: str, column: str, value: any):
        async with self._sessions() as session:
            await session.execute(update(DeeplinksTable).where(DeeplinksTable.link == link).values(
                {
                    column: getattr(DeeplinksTable, column) + value
                }
            ))
            await session.commit()

    async def set_activity(self, user_id: int):
        async with self._sessions() as session:
            await session.execute(update(UsersTable).where(UsersTable.user_id == user_id).values(
                activity=datetime.datetime.today()
            ))
            await session.commit()

    async def set_active(self, user_id: int, active: int):
        async with self._sessions() as session:
            await session.execute(update(UsersTable).where(UsersTable.user_id == user_id).values(
                active=active
            ))
            await session.commit()

    async def set_deeplink_value(self, deeplink_id: int, **kwargs):
        async with self._sessions() as session:
            await session.execute(update(DeeplinksTable).where(DeeplinksTable.id == deeplink_id).values(
                kwargs
            ))
            await session.commit()

    async def set_button_link(self, chat_id: int, link: str):
        async with self._sessions() as session:
            await session.execute(update(OpTable).where(OpTable.chat_id == chat_id).values(
                link=link
            ))
            await session.commit()

    async def set_task_button_link(self, chat_id: int, link: str):
        async with self._sessions() as session:
            await session.execute(update(TasksTable).where(TasksTable.chat_id == chat_id).values(
                link=link
            ))
            await session.commit()

    async def set_op_setting_value(self, column: str, value: any):
        async with self._sessions() as session:
            await session.execute(update(OpSettingsTable).values(
                {
                    column: value
                }
            ))
            await session.commit()

    async def set_tasks_setting_value(self, column: str, value: any):
        async with self._sessions() as session:
            await session.execute(update(TasksSettingsTable).values(
                {
                    column: value
                }
            ))
            await session.commit()

    async def update_views(self, id: int):
        async with self._sessions() as session:
            await session.execute(update(ViewsTable).where(ViewsTable.id == id).values(
                views=ViewsTable.views + 1
            ))
            await session.commit()

    async def update_deeplink_earn(self, link: str, earn: int):
        async with self._sessions() as session:
            await session.execute(update(DeeplinksTable).where(DeeplinksTable.link == link).values(
                earned=DeeplinksTable.earned + earn,
                today=DeeplinksTable.today + earn,
                week=DeeplinksTable.week + earn
            ))
            await session.commit()

    async def update_user_sub_days(self, user_id: int, days: int):
        async with self._sessions() as session:
            await session.execute(update(UserSubTable).where(UserSubTable.user_id == user_id).values(
                days_remain=UserSubTable.days_remain - days
            ))
            await session.commit()

    async def del_deeplink(self, id: int):
        async with self._sessions() as session:
            await session.execute(delete(DeeplinksTable).where(DeeplinksTable.id == id))
            await session.commit()

    async def del_link(self, link_id: str):
        async with self._sessions() as session:
            await session.execute(delete(OneTimeLinksIdsTable).where(OneTimeLinksIdsTable.link == link_id))
            await session.commit()

    async def del_admin(self, user_id: int):
        async with self._sessions() as session:
            await session.execute(delete(AdminsTable).where(AdminsTable.user_id == user_id))
            await session.commit()

    async def del_request_rate(self, id: int):
        async with self._sessions() as session:
            await session.execute(delete(RequestsRateTable).where(RequestsRateTable.id == id))
            await session.commit()

    async def del_sub_rate(self, id: int):
        async with self._sessions() as session:
            await session.execute(delete(SubsRateTable).where(SubsRateTable.id == id))
            await session.commit()

    async def del_user_sub(self, user_id: int):
        async with self._sessions() as session:
            await session.execute(delete(UserSubTable).where(UserSubTable.user_id == user_id))
            await session.commit()

    async def del_op_channel(self, chat_id: int):
        async with self._sessions() as session:
            await session.execute(delete(OpTable).where(OpTable.chat_id == chat_id))
            await session.commit()

    async def del_task_channel(self, chat_id: int):
        async with self._sessions() as session:
            await session.execute(delete(TasksTable).where(TasksTable.chat_id == chat_id))
            await session.commit()

    async def del_view(self, id: int):
        async with self._sessions() as session:
            await session.execute(delete(ViewsTable).where(ViewsTable.id == id))
            await session.commit()
