from datetime import datetime, time, timedelta

from aiogram import Bot

from database.action_data_class import DataInteraction
from services.api import get_flyer_tasks, get_subgram_tasks, check_subgram_task, check_flyer_task


async def build_op(user_id: int, premium: bool, session: DataInteraction, bot: Bot) -> list[dict]:
    user = await session.get_user(user_id)
    if user.sub:
        return []
    settings = await session.get_op_settings()
    print(f'user last op: {user.last_op}')
    print(f'last period: {datetime.now() - timedelta(hours=settings.period)}')
    if user.last_op and user.last_op > datetime.now() - timedelta(hours=settings.period):
        return []
    if settings.mode == 'flyer':
        links = await get_flyer_tasks(user_id, settings.flyer_slots)
        return links or []
    elif settings.mode == 'subgram':
        links = await get_subgram_tasks(user_id, premium, settings.subgram_slots)
        return links or []
    elif settings.mode == 'static':
        channels = await session.get_op()
        links = []
        for channel in channels:
            member = await bot.get_chat_member(chat_id=channel.chat_id, user_id=user.user_id)
            if member.status == 'left':
                links.append({
                    'link': channel.link,
                    'channel_id': channel.chat_id,
                    'type': 'static'
                })
        return links
    else:
        links = []
        if not premium:
            flyer_links = await get_flyer_tasks(user_id, settings.flyer_slots) or []
            subgram_links = await get_subgram_tasks(user_id, premium, settings.subgram_slots) or []
            channels = await session.get_op()
            static_links = []
            for channel in channels:
                member = await bot.get_chat_member(chat_id=channel.chat_id, user_id=user.user_id)
                if member.status == 'left':
                    static_links.append({
                        'link': channel.link,
                        'channel_id': channel.chat_id,
                        'type': 'static'
                    })
            links.extend(flyer_links)
            links.extend(subgram_links)
            links.extend(static_links)
            return links
        else:
            links = []
            free_slots = len(await session.get_op())
            flyer_links = await get_flyer_tasks(user_id, settings.flyer_slots + free_slots) or []
            if len(flyer_links) < settings.flyer_slots + free_slots:
                subgram_links = await get_subgram_tasks(user_id, premium, settings.subgram_slots + free_slots) or []
            else:
                subgram_links = await get_subgram_tasks(user_id, premium, settings.subgram_slots) or []
            links.extend(flyer_links)
            links.extend(subgram_links)
            return links


async def check_op(links: list[dict], user_id: int, bot: Bot) -> list[dict]:
    new_links = []
    for link in links:
        if link.get('type') == 'subgram':
            if not await check_subgram_task(user_id, link.get('link')):
                new_links.append(link)
        elif link.get('type') == 'flyer':
            if not await check_flyer_task(user_id, link.get('signature')):
                new_links.append(link)
        else:
            member = await bot.get_chat_member(chat_id=link.get('channel_id'), user_id=user_id)
            if member.status == 'left':
                new_links.append(link)
    return new_links
