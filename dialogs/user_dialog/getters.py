import random
import logging
from datetime import datetime

from aiogram import Bot
from aiogram.types import CallbackQuery, User, Message, InlineKeyboardButton, InlineKeyboardMarkup, LabeledPrice
from aiogram.enums import ChatAction
from aiogram_dialog import DialogManager, ShowMode
from aiogram_dialog.api.entities import MediaAttachment
from aiogram_dialog.widgets.kbd import Button, Select
from aiogram_dialog.widgets.input import ManagedTextInput, MessageInput

from services.op_builder import build_op, check_op
from services.tasks_builder import build_tasks, check_tasks as check_build_tasks
from services.views_manager import send_view

from utils.wrapper_funcs import generate_wrapper
from utils.ai_utils import RequestModel, solve_task, generate_essay as gen_essay
from database.action_data_class import DataInteraction
from config_data.config import load_config, Config
from states.state_groups import startSG


config: Config = load_config()
logger = logging.getLogger(__name__)

essay_types = {
    'literary': 'Литературное',
    'argumentative': 'Рассуждение',
    'descriptive': 'Описание',
    'narrative': 'Повествование',
    'ege': 'ЕГЭ',
    'oge': 'ОГЭ',
    'final': 'Итоговое',
    'free': 'Свободная тема'
}


async def generate_text_answer(user_id: int, premium: bool, msg: Message, dialog_manager: DialogManager, session: DataInteraction, request: RequestModel = None):
    if not request:
        if msg.text:
            request = RequestModel(
                content=msg.text,
                content_type='text'
            )

        elif msg.photo:
            photo = msg.photo[-1]
            file = await msg.bot.get_file(photo.file_id)
            content = await msg.bot.download_file(file.file_path)

            request = RequestModel(
                content=content.read(),
                content_type='image',
                file_name=f"{photo.file_id}.jpg",
                mime_type="image/jpeg",
                additional_context=msg.caption
            )

        elif msg.voice:
            file = await msg.bot.get_file(msg.voice.file_id)
            content = await msg.bot.download_file(file.file_path)

            request = RequestModel(
                content=content.read(),
                content_type='audio',
                file_name=f"{msg.voice.file_id}.ogg",
                mime_type="audio/ogg"
            )

        elif msg.document:
            file = await msg.bot.get_file(msg.document.file_id)
            content = await msg.bot.download_file(file.file_path)

            request = RequestModel(
                content=content.read(),
                content_type='document',
                file_name=msg.document.file_name,
                mime_type=msg.document.mime_type,
                additional_context=msg.caption
            )


        else:
            await msg.answer("❌ Пока что мы поддерживаем только текст, аудио, изображения и файлы\n"
                             "Пожалуйста попробуйте еще раз")
            await dialog_manager.switch_to(startSG.get_task)
            return

    links = await build_op(user_id, premium, session, msg.bot)
    if links:
        dialog_manager.dialog_data['links'] = links
        dialog_manager.dialog_data['func'] = 'task'
        dialog_manager.dialog_data['request'] = request.model_dump()
        await dialog_manager.switch_to(startSG.sub)
        return

    await msg.bot.send_chat_action(
        chat_id=user_id,
        action=ChatAction.TYPING
    )

    result = await generate_wrapper(
        solve_task,
        msg.bot,
        user_id,
        4,
        request
    )
    if isinstance(result, dict):
        await msg.answer(f'🚨Во время решения задачи произошла какая-то ошибка:\n<code>{result.get("error")}</code>'
                         f'\n\n<em>Пожалуйста попробуйте снова или обратитесь в поддержку</em>')
        await dialog_manager.switch_to(startSG.get_task)
        return

    await msg.answer(result)

    user = await session.get_user(user_id)

    await session.increment_user_value(user.user_id, 'balance', -1)
    if user.free_gens:
        await session.increment_user_value(user.user_id, 'free_gens', -1)
    await session.increment_static_value('gens', 1)

    if user.join:
        await session.increment_deeplink_value(user.join, 'gens', 1)

    dialog_manager.dialog_data.clear()
    await dialog_manager.switch_to(startSG.start)
    if not user.sub:
        if random.randint(1, 3) == 2:
            await send_view(msg.chat.id, msg.bot, session)


async def generate_essay(user_id: int, premium: bool, msg: Message, dialog_manager: DialogManager, session: DataInteraction):
    links = await build_op(user_id, premium, session, msg.bot)
    if links:
        dialog_manager.dialog_data['links'] = links
        dialog_manager.dialog_data['func'] = 'essay'
        await dialog_manager.switch_to(startSG.sub)
        return
    theme = dialog_manager.dialog_data.get('theme')
    grade = dialog_manager.dialog_data.get('grade')
    essay_type = dialog_manager.dialog_data.get('essay_type')
    examples = dialog_manager.dialog_data.get('examples')
    words = dialog_manager.dialog_data.get('words')

    await msg.bot.send_chat_action(
        chat_id=user_id,
        action=ChatAction.TYPING
    )

    result = await generate_wrapper(
        gen_essay,
        msg.bot,
        user_id,
        4,
        theme, grade, words, essay_type, examples
    )
    if isinstance(result, dict):
        await msg.answer(f'🚨Во время написания сочинения произошла какая-то ошибка:\n<code>{result.get("error")}</code>'
                         f'\n\n<em>Пожалуйста попробуйте снова или обратитесь в поддержку</em>')
        await dialog_manager.switch_to(startSG.get_essay_theme)
        return

    await msg.answer(result)

    user = await session.get_user(user_id)

    await session.increment_user_value(user.user_id, 'balance', -1)
    if user.free_gens:
        await session.increment_user_value(user.user_id, 'free_gens', -1)
    await session.increment_static_value('gens', 1)

    if user.join:
        await session.increment_deeplink_value(user.join, 'gens', 1)

    dialog_manager.dialog_data.clear()
    await dialog_manager.switch_to(startSG.start)
    if not user.sub:
        if random.randint(1, 3) == 2:
            await send_view(msg.chat.id, msg.bot, session)


async def start_getter(event_from_user: User, dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    admin = False
    admins = [*config.bot.admin_ids]
    admins.extend([admin.user_id for admin in await session.get_admins()])
    if event_from_user.id in admins:
        admin = True

    sponsor = False
    if event_from_user.id in [user.user_id for user in await session.get_sponsors()]:
        sponsor = True
    return {
        'sponsors': sponsor,
        'admin': admin
    }


async def get_task(msg: Message, widget: MessageInput, dialog_manager: DialogManager):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    user = await session.get_user(msg.from_user.id)
    if user.balance < 1:
        await dialog_manager.switch_to(startSG.enough_balance)
        return
    await generate_text_answer(msg.from_user.id, msg.from_user.is_premium, msg, dialog_manager, session)


async def get_essay_theme(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    dialog_manager.dialog_data['theme'] = text
    await dialog_manager.switch_to(startSG.choose_class)


async def choose_class_getter(dialog_manager: DialogManager, **kwargs):
    grades = ['5️⃣', '6️⃣', '7️⃣', '8️⃣', '9️⃣', '🔟', '1️⃣1️⃣']
    buttons = []
    counter = 5
    for grade in grades:
        buttons.append((grade, counter))
        counter += 1
    return {
        'items': buttons
    }


async def class_select(clb: CallbackQuery, widget: Select, dialog_manager: DialogManager, item_id: str):
    dialog_manager.dialog_data['grade'] = int(item_id)
    await dialog_manager.switch_to(startSG.choose_essay_type)
    # session: DataInteraction = dialog_manager.middleware_data.get('session')
    # user = await session.get_user(clb.from_user.id)
    # if user.balance < 1 and not user.free_gens:
    #     await dialog_manager.switch_to(startSG.enough_balance)
    #     return
    # dialog_manager.dialog_data['grade'] = int(item_id)
    # await generate_essay(clb.from_user.id, clb.from_user.is_premium, clb.message, dialog_manager, session)


async def choose_essay_type_getter(dialog_manager: DialogManager, **kwargs):
    buttons = []
    for key, value in essay_types.items():
        buttons.append((value, key))
    return {
        'items': buttons
    }


async def essay_type_select(clb: CallbackQuery, widget: Select, dialog_manager: DialogManager, item_id: str):
    dialog_manager.dialog_data['essay_type'] = essay_types.get(item_id)
    await dialog_manager.switch_to(startSG.get_essay_examples)


async def get_essay_examples(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    try:
        examples = [{'author': arg.split('-')[0].strip(), 'title': arg.split('-')[1].strip()} for arg in text.split('\n')]
    except Exception:
        await msg.answer('Вы ввели аргументы не в том формате, пожалуйста попробуйте еще раз')
        return
    dialog_manager.dialog_data['examples'] = examples
    await dialog_manager.switch_to(startSG.get_target_words)


async def get_target_words(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    try:
        words = int(text)
    except Exception:
        await msg.answer('Объем слов должен быть числом, пожалуйста попробуйте снова')
        return
    dialog_manager.dialog_data['words'] = words
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    user = await session.get_user(msg.from_user.id)
    if user.balance < 1:
        await dialog_manager.switch_to(startSG.enough_balance)
        return
    await generate_essay(msg.from_user.id, msg.from_user.is_premium, msg, dialog_manager, session)


async def buy_requests_getter(event_from_user: User, dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    user = await session.get_user(event_from_user.id)
    requests = list(await session.get_request_rates())
    requests.sort(key=lambda x: x.amount)
    requests.reverse()
    buttons = []
    for request in requests:
        buttons.append((f'{request.amount}🪄-⭐️{request.cost} stars', request.id))
    return {
        'items': buttons,
        'balance': user.balance if user else 0
    }


async def buy_request_select(clb: CallbackQuery, widget: Select, dialog_manager: DialogManager, item_id: str):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    request = await session.get_request_rate(int(item_id))
    if not request:
        await clb.answer('Тариф не найден. Обновите меню и попробуйте снова.', show_alert=True)
        await dialog_manager.update({})
        return
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text='Заплатить', pay=True)],
        ]
    )
    prices = [LabeledPrice(label="XTR", amount=request.cost)]
    try:
        await clb.bot.send_invoice(
            chat_id=clb.from_user.id,
            title=f'Покупка {request.amount} запросов',
            description='Покупка запросов',
            payload=f'request_{request.id}',
            currency="XTR",
            prices=prices,
            provider_token="",
            reply_markup=keyboard
        )
        await clb.answer()
        await dialog_manager.switch_to(startSG.payment_processing_requests)
    except Exception as err:
        logger.exception('Failed to send request invoice: %s', err)
        await clb.answer('Не удалось открыть оплату. Попробуйте позже.', show_alert=True)


async def buy_sub_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    subs = list(await session.get_sub_rates())
    subs.sort(key=lambda x: x.amount)
    subs.reverse()
    buttons = []
    for sub in subs:
        buttons.append((f'{sub.amount}🪄 в день -⭐️{sub.cost}', sub.id))

    return {
        'items': buttons
    }


async def buy_sub_select(clb: CallbackQuery, widget: Select, dialog_manager: DialogManager, item_id: str):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    sub = await session.get_sub_rate(int(item_id))
    if not sub:
        await clb.answer('Тариф подписки не найден. Обновите меню и попробуйте снова.', show_alert=True)
        await dialog_manager.update({})
        return
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text='Заплатить', pay=True)],
        ]
    )
    prices = [LabeledPrice(label="XTR", amount=sub.cost)]
    try:
        await clb.bot.send_invoice(
            chat_id=clb.from_user.id,
            title='Покупка подписки',
            description='Покупка подписки',
            payload=f'sub_{sub.id}',
            currency="XTR",
            prices=prices,
            provider_token="",
            reply_markup=keyboard
        )
        await clb.answer()
        await dialog_manager.switch_to(startSG.payment_processing_sub)
    except Exception as err:
        logger.exception('Failed to send sub invoice: %s', err)
        await clb.answer('Не удалось открыть оплату. Попробуйте позже.', show_alert=True)


async def profile_getter(event_from_user: User, dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    user = await session.get_user(event_from_user.id)
    username = user.username if user.username and user.username != 'Отсутствует' else 'нет username'
    username_for_copy = f'@{username}' if username != 'нет username' and not username.startswith('@') else username
    solved_tasks = user.earn if getattr(user, 'earn', None) is not None else 0
    sub_days = user.sub.days_remain if user.sub else 0

    text = (
        '<b>👤 Профиль</b>\n\n'
        '<blockquote>'
        f'• <b>Имя:</b> <code>{username_for_copy}</code>\n'
        f'• <b>Количество решенных задач:</b> {solved_tasks}\n'
        f'• <b>Количество генераций доступных:</b> {user.balance}\n'
        f'• <b>Количество приглашенных друзей:</b> {user.refs}\n'
        f'• <b>Дней подписки:</b> {sub_days}'
        '</blockquote>\n\n'
        '🎁 <b>Реферальная система</b>\n'
        '<blockquote expandable>'
        'Приглашай друзей по своей ссылке. Как только друг решит одну задачу, '
        'ты получишь <b>1 бесплатную генерацию</b>.'
        '</blockquote>'
    )

    return {
        'text': text,
        'ref_url': f'http://t.me/share/url?url=https://t.me/gdzavrikbot?start={event_from_user.id}'
    }


async def ref_menu_getter(event_from_user: User, dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    user = await session.get_user(event_from_user.id)
    text = '...'

    return {
        'text': text,
        'ref_url': f'http://t.me/share/url?url=https://t.me/gdzavrikbot?start={event_from_user.id}'
    }


async def help_getter(event_from_user: User, dialog_manager: DialogManager, **kwargs):
    text = (
        '<b>🧑‍💻 Помощь</b>\n\n'
        'Если вдруг что-то непонятно или возникли вопросы — '
        'пиши в поддержку: @gdzavrik_support_bot'
    )

    return {
        'text': text
    }


async def enough_balance_getter(event_from_user: User, dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    user = await session.get_user(event_from_user.id)
    text = '...'
    return {
        'text': text,
        'ref_url': f'http://t.me/share/url?url=https://t.me/gdzavrikbot?start={event_from_user.id}'
    }


async def sub_getter(event_from_user: User, dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    links: list[dict] = dialog_manager.dialog_data.get('links')
    buttons = []
    counter = 1
    for link in links:
        buttons.append((f'Спонсор {counter}', link.get('link'), f'sponsor_{counter}'))
        counter += 1
    return {
        'text': 'Чтобы продолжить пожалуйста подпишитесь на наших спонсоров',
        'items': buttons
    }


async def check_sub(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    links = dialog_manager.dialog_data.get('links')
    links = await check_op(links, clb.from_user.id, clb.bot)
    if links:
        await clb.answer('Вы подписались не все каналы')
        dialog_manager.dialog_data['links'] = links
        await dialog_manager.switch_to(startSG.sub)
        return
    await session.set_user_value(clb.from_user.id, 'last_op', datetime.now())
    user = await session.get_user(clb.from_user.id)
    if not user.op:
        await session.increment_user_value(clb.from_user.id, 'balance', 2)
        await session.set_user_value(clb.from_user.id, 'op', True)
        # Уведомление о начислении
        try:
            updated_user = await session.get_user(clb.from_user.id)
            bot = dialog_manager.middleware_data.get('bot')
            gen_word = 'генерацию' if updated_user.balance == 1 else 'генерации' if updated_user.balance <= 4 else 'генераций'
            await bot.send_message(
                clb.from_user.id,
                f'<tg-emoji emoji-id="5463289097336405244">⭐️</tg-emoji> <b>Вам начислено 2 генерации</b>\n\n'
                f'Всего доступно: <code>{updated_user.balance} {gen_word}</code>'
            )
        except Exception:
            pass
        if user.referral:
            await session.increment_user_value(user.referral, 'balance', 3)
            await session.increment_user_value(user.referral, 'earn', 3)
            # Уведомление рефералу
            try:
                referral_user = await session.get_user(user.referral)
                bot = dialog_manager.middleware_data.get('bot')
                gen_word = 'генерацию' if referral_user.balance == 1 else 'генерации' if referral_user.balance <= 4 else 'генераций'
                await bot.send_message(
                    user.referral,
                    f'<tg-emoji emoji-id="5463289097336405244">⭐️</tg-emoji> <b>Вам начислено 3 генерации</b>\n\n'
                    f'Всего доступно: <code>{referral_user.balance} {gen_word}</code>\n\n'
                    'Ваш реферал прошёл обязательную подписку!'
                )
            except Exception:
                pass
    func = dialog_manager.dialog_data.get('func')
    if func == 'task':
        request = dialog_manager.dialog_data.get('request')
        request = RequestModel.model_validate(request)
        await generate_text_answer(clb.from_user.id, clb.from_user.is_premium, clb.message, dialog_manager, session, request=request)
    else:
        await generate_essay(clb.from_user.id, clb.from_user.is_premium, clb.message, dialog_manager, session)


async def tasks_getter(event_from_user: User, dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    links: list[dict] = dialog_manager.dialog_data.get('links')
    if not links:
        bot: Bot = dialog_manager.middleware_data.get('bot')
        links = await build_tasks(event_from_user.id, event_from_user.is_premium, session, bot)
        links = (links or [])[:2]
        dialog_manager.dialog_data['links'] = links
    
    # Если заданий нет - показываем сообщение
    if not links:
        return {
            'items': [],
            'has_tasks': False,
            'text': '❌ <b>Задания временно закончились</b>\n\nПопробуйте позже или выберите другой способ получения генераций'
        }
    
    buttons = []
    counter = 1
    for link in links:
        buttons.append((f'Спонсор {counter}', link.get('link'), f'sponsor_{counter}'))
        counter += 1
    return {
        'items': buttons,
        'has_tasks': True,
        'text': 'Чтобы получить бесплатные генерации, подпишитесь на 2 канала ниже\n\nЗа каждую выполненную подписку: +2 генерации'
    }


async def check_tasks(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    current_links = dialog_manager.dialog_data.get('links') or []
    completed_count = dialog_manager.dialog_data.get('tasks_completed_count', 0)

    links = await check_build_tasks(current_links, clb.from_user.id, clb.bot)
    newly_completed = len(current_links) - len(links)
    if newly_completed > 0:
        completed_count += newly_completed
        dialog_manager.dialog_data['tasks_completed_count'] = completed_count

    if links:
        await clb.answer('Вы подписались не все каналы')
        dialog_manager.dialog_data['links'] = links
        await dialog_manager.switch_to(startSG.tasks)
        return
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    reward_amount = completed_count * 2 if completed_count > 0 else 0
    if reward_amount > 0:
        await session.increment_user_value(clb.from_user.id, 'balance', reward_amount)
        # Уведомление о начислении
        try:
            updated_user = await session.get_user(clb.from_user.id)
            bot = dialog_manager.middleware_data.get('bot')
            reward_word = 'генерацию' if reward_amount == 2 else 'генерации' if reward_amount <= 4 else 'генераций'
            balance_word = 'генерацию' if updated_user.balance == 1 else 'генерации' if updated_user.balance <= 4 else 'генераций'
            await bot.send_message(
                clb.from_user.id,
                f'<tg-emoji emoji-id="5463289097336405244">⭐️</tg-emoji> <b>Вам начислено {reward_amount} {reward_word}</b>\n\n'
                f'Всего доступно: <code>{updated_user.balance} {balance_word}</code>'
            )
        except Exception:
            pass
    await clb.answer('Задания выполнены!')
    dialog_manager.dialog_data.clear()
    await dialog_manager.switch_to(startSG.start)
