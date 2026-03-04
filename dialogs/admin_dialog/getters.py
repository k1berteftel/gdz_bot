import os
import datetime

from aiogram import Bot
from aiogram.types import CallbackQuery, User, Message, FSInputFile, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram_dialog import DialogManager, ShowMode
from aiogram_dialog.api.entities import MediaAttachment
from aiogram_dialog.widgets.kbd import Button, Select
from aiogram_dialog.widgets.input import ManagedTextInput, MessageInput
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from utils.build_ids import get_random_id
from utils.schedulers import send_messages
from database.action_data_class import DataInteraction
from config_data.config import load_config, Config
from states.state_groups import startSG, adminSG


op_modes = {
    'subgram': 'Subgram',
    'flyer': 'Flyer',
    'static': 'Свои ресуры',
    'combo': 'Комбинированный'
}


async def get_static(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    users = await session.get_users()
    active = 0
    entry = {
        'today': 0,
        'yesterday': 0,
        '2_day_ago': 0
    }
    activity = 0
    refs = 0
    op = 0
    premium = 0
    for user in users:
        if user.active:
            active += 1
        for day in range(0, 3):
            #print(user.entry.date(), (datetime.datetime.today() - datetime.timedelta(days=day)).date())
            if user.entry.date() == (datetime.datetime.today() - datetime.timedelta(days=day)).date():
                if day == 0:
                    entry['today'] = entry.get('today') + 1
                elif day == 1:
                    entry['yesterday'] = entry.get('yesterday') + 1
                else:
                    entry['2_day_ago'] = entry.get('2_day_ago') + 1
        if user.activity.timestamp() > (datetime.datetime.today() - datetime.timedelta(days=1)).timestamp():
            activity += 1
        if user.referral:
            refs += 1
        if user.op:
            op += 1
        if user.premium:
            premium += 1

    static = await session.get_statistics()

    text = (f'<b>Статистика на {datetime.datetime.today().strftime("%d-%m-%Y")}</b>\n\nВсего пользователей: {len(users)}'
            f'\n - Из них премиум: {premium}'
            f'\n - Активные пользователи(не заблокировали бота): {active}\n - Пользователей заблокировали '
            f'бота: {len(users) - active}\n - Приглашено по реф. ссылкам: {refs}\n - Провзаимодействовали с ботом за '
            f'последние 24 часа: {activity}\n - Прошло ОП: {round(op/len(users)*100, 1)}%\n - Всего решено задач: {static.gens}\n\n'
            f'<b>Прирост аудитории:</b>\n - За сегодня: +{entry.get("today")}\n - Вчера: +{entry.get("yesterday")}'
            f'\n - Позавчера: + {entry.get("2_day_ago")}\n\n<b>Доход</b>:\n - За сегодня: {static.today}⭐️'
            f'\n - За неделю: {static.week}⭐️\n - За месяц: {static.month}⭐️\n - За все время: {static.total}⭐️')
    await clb.message.answer(text=text)


async def views_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    views = await session.get_views()
    text = ''
    counter = 1
    for view in views:
        text += f'{counter}. {view.views}/{view.limit if view.limit else "♾️"}\n'
        counter += 1
    return {
        'views': text
    }


async def get_view_limit(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    try:
        limit = int(text)
    except Exception:
        await msg.answer('Условие должно быть числом, пожалуйста попробуйте еще раз')
        return
    dialog_manager.dialog_data['limit'] = limit
    await dialog_manager.switch_to(adminSG.get_view_post)


async def get_view_post(msg: Message, widget: MessageInput, dialog_manager: DialogManager):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    limit = dialog_manager.dialog_data.get('limit')
    text = None
    url = None
    if msg.reply_markup:
        try:
            text = msg.reply_markup.inline_keyboard[0][0].text
            url = msg.reply_markup.inline_keyboard[0][0].url
        except Exception:
            ...
    await session.add_views(
        msg_id=msg.message_id,
        chat_id=msg.chat.id,
        limit=limit,
        text=text,
        url=url
    )
    await msg.answer('Показ был успешно добавлен')
    dialog_manager.dialog_data.clear()
    await dialog_manager.switch_to(adminSG.views)


async def del_view_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    views = await session.get_views()
    buttons = []
    counter = 1
    for view in views:
        buttons.append((f'{counter}. {view.views}/{view.limit if view.limit else "♾️"}', view.id))
        counter += 1
    return {
        'items': buttons
    }


async def del_view(clb: CallbackQuery, widget: Select, dialog_manager: DialogManager, item_id: str):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    await session.del_view(int(item_id))
    await dialog_manager.update({})


async def get_users_txt(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    users = await session.get_users()
    with open('users.txt', 'a+') as file:
        for user in users:
            file.write(f'{user.user_id}\n')
    await clb.message.answer_document(
        document=FSInputFile(path='users.txt')
    )
    try:
        os.remove('users.txt')
    except Exception:
        ...


async def op_settings_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    settings = await session.get_op_settings()
    mode = op_modes.get(settings.mode)
    return {
        'mode': mode,
        'subgram': settings.subgram_slots,
        'flyer': settings.flyer_slots,
        'period': settings.period
    }


async def toggle_mode(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    settings = await session.get_op_settings()
    modes = list(op_modes.keys())
    for i in range(0, len(modes)):
        if modes[i] == settings.mode:
            try:
                new_mode = modes[i+1]
            except Exception:
                new_mode = modes[0]
            await session.set_op_setting_value('mode', new_mode)
            await dialog_manager.update({})
            return


async def setting_switcher(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    value = clb.data.split('_')[0]
    dialog_manager.dialog_data['value'] = value
    await dialog_manager.switch_to(adminSG.get_setting_value)


async def get_setting_value_getter(dialog_manager: DialogManager, **kwargs):
    value = dialog_manager.dialog_data.get('value')
    if value == 'subgram':
        text = 'Введите новое кол-во слотов для subgram'
    elif value == 'flyer':
        text = 'Введите новое кол-во слотов для flyer'
    else:
        text = 'Введите новый период ОП'
    return {
        'text': text
    }


async def get_setting_value(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    try:
        value = int(text)
    except Exception:
        await msg.answer('Новое значение должно быть числом, пожалуйста попробуйте снова')
        return
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    value_mode = dialog_manager.dialog_data.get('value')
    if value_mode in ['subgram', 'flyer']:
        value_mode = value_mode + '_slots'
        text = 'Кол-во слотов было обновлено'
    else:
        text = 'Период подписки был обновлен'
    await session.set_op_setting_value(value_mode, value)
    await msg.answer(text)
    await dialog_manager.switch_to(adminSG.op_settings)


async def save_without_link(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    bot: Bot = dialog_manager.middleware_data.get('bot')
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    chat_id = dialog_manager.dialog_data.get('chat_id')
    chat = await bot.get_chat(chat_id)
    await session.add_op(
        chat_id=chat_id,
        name=chat.title,
        link=chat.invite_link,
    )
    await clb.answer('Кнопка на ОП была успешно сохранена')
    dialog_manager.dialog_data.clear()
    await dialog_manager.switch_to(adminSG.start)


async def get_button_link(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    if len(text.split('/')) <= 1:
        await msg.answer('Вы ввели ссылку не в том формате, пожалуйста попробуйте снова')
        return
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    bot: Bot = dialog_manager.middleware_data.get('bot')
    chat_id = dialog_manager.dialog_data.get('chat_id')
    chat = await bot.get_chat(chat_id)
    await session.add_op(
        chat_id=chat_id,
        name=chat.title,
        link=text,
    )
    await msg.answer('Кнопка на ОП была успешно сохранена')
    dialog_manager.dialog_data.clear()
    await dialog_manager.switch_to(adminSG.op_menu)


async def op_buttons_switcher(clb: CallbackQuery, widget: Select, dialog_manager: DialogManager, item_id: str):
    dialog_manager.dialog_data['chat_id'] = int(item_id)
    await dialog_manager.switch_to(adminSG.button_menu)


async def button_menu_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    chat_id = dialog_manager.dialog_data.get('chat_id')
    button = await session.get_op_by_chat_id(chat_id)
    return {
        'channel_name': button.name,
        'channel_link': button.link
    }


async def del_op_channel(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    chat_id = dialog_manager.dialog_data.get('chat_id')
    await session.del_op_channel(chat_id)
    await clb.answer('Канал был успешно удален с ОП')
    dialog_manager.dialog_data.clear()
    await dialog_manager.switch_to(adminSG.op_menu)


async def change_button_link(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    chat_id = dialog_manager.dialog_data.get('chat_id')
    await session.set_button_link(chat_id, link=text)
    await dialog_manager.switch_to(adminSG.button_menu)


async def op_menu_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    categories = await session.get_op()
    text = ''
    buttons = []
    count = 1
    for category in categories:
        buttons.append((category.name, category.chat_id))
        text += f'{count}: {category.name} - {category.link}\n'
        count += 1
    return {
        'buttons': text,
        'items': buttons
    }


async def get_op_channel(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    await msg.delete()
    try:
        chat_id = int(text)
    except Exception:
        fragments = text.split('/')
        if len(fragments) <= 1:
            await msg.answer('Отправленное вами сообщение не воспринимается ссылок, пожалуйста попробуйте еще раз')
            return
        chat_id = '@' + fragments[-1]
    try:
        chat = await msg.bot.get_chat(chat_id)
    except Exception:
        await msg.answer('К сожалению такого канала не найдено или вы не добавили бота в канал | чат c '
                         'админскими правами, пожалуйста попробуйте снова')
        return
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    op_channels = await session.get_op()
    if chat.id in [channel.chat_id for channel in op_channels]:
        await msg.answer('Этот канал уже добавлен на ОП, чтобы добавить его повторно удалите его')
        return
    dialog_manager.dialog_data['chat_id'] = chat.id
    await dialog_manager.switch_to(adminSG.get_button_link)


async def requests_menu_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    requests = list(await session.get_request_rates())
    requests.sort(key=lambda x: x.amount)
    requests.reverse()
    text = ''
    for request in requests:
        text += f'({request.id}) {request.amount}🪄 - {request.cost}⭐️\n'

    return {
        'rates': text
    }


async def get_request_amount(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    try:
        amount = int(text)
    except Exception:
        await msg.answer('Вводимое количество запросов должно быть числом, пожалуйста попробуйте еще раз')
        return
    dialog_manager.dialog_data['amount'] = amount
    await dialog_manager.switch_to(adminSG.get_request_cost)


async def get_request_cost(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    try:
        cost = int(text)
    except Exception:
        await msg.answer('Вводимая стоимость тарифа должна быть числом, пожалуйста попробуйте еще раз')
        return
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    amount = dialog_manager.dialog_data.get('amount')
    await session.add_request_rate(amount, cost)
    await msg.answer('Новый тариф был успешно добавлен')
    dialog_manager.dialog_data.clear()
    await dialog_manager.switch_to(adminSG.requests_menu)


async def del_request_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    requests = list(await session.get_request_rates())
    requests.sort(key=lambda x: x.amount)
    requests.reverse()
    buttons = []
    for request in requests:
        buttons.append((f'({request.id}) {request.amount}🪄 - {request.cost}⭐️', request.id))
    return {
        'items': buttons
    }


async def del_request(clb: CallbackQuery, widget: Select, dialog_manager: DialogManager, item_id: str):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    await session.del_request_rate(int(item_id))
    await clb.answer('Тариф был успешно удален')
    await dialog_manager.update({})


async def subs_menu_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    subs = list(await session.get_sub_rates())
    subs.sort(key=lambda x: x.amount)
    subs.reverse()
    text = ''
    for sub in subs:
        text += f'({sub.id}) {sub.amount}🪄 - {sub.cost}⭐️|{sub.period} дней\n'

    return {
        'rates': text
    }


async def get_sub_amount(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    try:
        amount = int(text)
    except Exception:
        await msg.answer('Вводимое количество запросов должно быть числом, пожалуйста попробуйте еще раз')
        return
    dialog_manager.dialog_data['amount'] = amount
    await dialog_manager.switch_to(adminSG.get_sub_cost)


async def get_sub_cost(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    try:
        cost = int(text)
    except Exception:
        await msg.answer('Вводимая стоимость подписки должна быть числом, пожалуйста попробуйте еще раз')
        return
    dialog_manager.dialog_data['cost'] = cost
    await dialog_manager.switch_to(adminSG.get_sub_period)


async def get_sub_period(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    try:
        period = int(text)
    except Exception:
        await msg.answer('Вводимый период подписки должен быть числом, пожалуйста попробуйте еще раз')
        return
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    amount = dialog_manager.dialog_data.get('amount')
    cost = dialog_manager.dialog_data.get('cost')
    await session.add_sub_rate(amount, cost, period)
    await msg.answer('Новый тариф был успешно добавлен')
    dialog_manager.dialog_data.clear()
    await dialog_manager.switch_to(adminSG.subs_menu)


async def del_sub_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    subs = list(await session.get_sub_rates())
    subs.sort(key=lambda x: x.amount)
    subs.reverse()
    buttons = []
    for sub in subs:
        buttons.append((f'(({sub.id}) {sub.amount}🪄 - {sub.cost}⭐️|{sub.period} дней', sub.id))
    return {
        'items': buttons
    }


async def del_sub(clb: CallbackQuery, widget: Select, dialog_manager: DialogManager, item_id: str):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    await session.del_sub_rate(int(item_id))
    await clb.answer('Тариф был успешно удален')
    await dialog_manager.update({})


async def deeplinks_menu_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    buttons = dialog_manager.dialog_data.get('deeplinks')
    if not buttons:
        links = await session.get_deeplinks()
        buttons = [(f'{link.name} ({link.entry})', link.id) for link in links]
        buttons = [buttons[i:i + 10] for i in range(0, len(buttons), 10)]
        dialog_manager.dialog_data['deeplinks'] = buttons
    page = dialog_manager.dialog_data.get('page')
    if not page:
        page = 0
        dialog_manager.dialog_data['page'] = page
    not_first = False
    not_last = False
    if page != 0:
        not_first = True
    if len(buttons) and page != len(buttons) - 1:
        not_last = True
    print(buttons)
    return {
        'items': buttons[page] if buttons else [],
        'page': f'{page + 1}/{len(buttons)}',
        'not_first': not_first,
        'not_last': not_last
    }


async def deeplinks_pager(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    page = dialog_manager.dialog_data.get('page')
    action = clb.data.split('_')[0]
    if action == 'back':
        page -= 1
    else:
        page += 1
    dialog_manager.dialog_data['page'] = page
    await dialog_manager.switch_to(adminSG.deeplinks_menu)


async def get_deeplink_name(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    dialog_manager.dialog_data['name'] = text
    await dialog_manager.switch_to(adminSG.choose_deeplink_divider)


async def divider_choose(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    name = dialog_manager.dialog_data.get('name')
    data = clb.data.split('_')[0]
    if data == 'no':
        await session.add_deeplink(name, name)
    else:
        divider = float('1.' + data)
        await session.add_deeplink(name, name, divider)

    links = await session.get_deeplinks()
    buttons = [(f'{link.name} ({link.entry})', link.id) for link in links]
    buttons = [buttons[i:i + 10] for i in range(0, len(buttons), 10)]
    dialog_manager.dialog_data['deeplinks'] = buttons
    await dialog_manager.switch_to(adminSG.deeplinks_menu)


async def deeplink_choose(clb: CallbackQuery, widget: Select, dialog_manager: DialogManager, item_id: str):
    dialog_manager.dialog_data['deeplink_id'] = int(item_id)
    await dialog_manager.switch_to(adminSG.deeplink_menu)


async def deeplink_menu_getter(dialog_manager: DialogManager, **kwargs):
    deeplink_id = dialog_manager.dialog_data.get('deeplink_id')
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    deeplink = await session.get_deeplink(deeplink_id)
    users = [user for user in await session.get_users() if user.join and user.join == deeplink.link]
    active = 0
    entry = {
        'today': 0,
        'yesterday': 0,
        '2_day_ago': 0
    }
    refs = 0
    op = 0
    premium = 0
    activity = 0
    for user in users:
        if user.active:
            active += 1
        for day in range(0, 3):
            #print(user.entry.date(), (datetime.datetime.today() - datetime.timedelta(days=day)).date())
            if user.entry.date() == (datetime.datetime.now() - datetime.timedelta(days=day)).date():
                if day == 0:
                    entry['today'] = entry.get('today') + 1
                elif day == 1:
                    entry['yesterday'] = entry.get('yesterday') + 1
                else:
                    entry['2_day_ago'] = entry.get('2_day_ago') + 1
        if user.activity.timestamp() > (datetime.datetime.today() - datetime.timedelta(days=1)).timestamp():
            activity += 1
        refs += user.refs
        if user.op:
            op += 1
        if user.premium:
            premium += 1

    text = (f'<b>({deeplink.name}) 🗓 Cоздано: {datetime.datetime.today().strftime("%d-%m-%Y")}</b>\n\nОбщее:\nВсего: {len(users)}'
            f'\n - Из них премиум: {premium}\n - Активны: {active}\n - Заблокировали бота: {len(users) - active}'
            f'\n - Прошло ОП: {round(op/len(users)*100, 1) if op else 0}%\n - Пригласили рефералов: {refs}\n'
            f' - Заходили в бота последние сутки: {activity}\n - Генераций: {deeplink.gens}\n\nРост:\n - За сегодня: +{entry.get("today")}\n'
            f' - Вчера: +{entry.get("yesterday")}\n - Позавчера: + {entry.get("2_day_ago")}\n\nЗаработано:\n'
            f' - Всего: {deeplink.earned}⭐️\n - За сегодня: {deeplink.today}⭐️\n - За неделю: {deeplink.week}⭐️\n\n'
            f'<b>🔗 Ссылка:</b> <code>https://t.me/gdzavrikbot?start={deeplink.link}</code>')
    return {'text': text}


async def del_deeplink(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    deeplink_id = dialog_manager.dialog_data.get('deeplink_id')
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    await session.del_deeplink(deeplink_id)

    await clb.answer('Данный диплинк был успешно удален')

    links = await session.get_deeplinks()
    buttons = [(f'{link.name} ({link.entry})', link.id) for link in links]
    buttons = [buttons[i:i + 10] for i in range(0, len(buttons), 10)]
    dialog_manager.dialog_data['deeplinks'] = buttons
    dialog_manager.dialog_data['page'] = 0
    dialog_manager.dialog_data['deeplink_id'] = None
    await dialog_manager.switch_to(adminSG.deeplinks_menu)


async def del_admin(clb: CallbackQuery, widget: Select, dialog_manager: DialogManager, item_id: str):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    await session.del_admin(int(item_id))
    await clb.answer('Админ был успешно удален')
    await dialog_manager.switch_to(adminSG.admin_menu)


async def admin_del_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    admins = await session.get_admins()
    buttons = []
    for admin in admins:
        buttons.append((admin.name, admin.user_id))
    return {'items': buttons}


async def refresh_url(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    id: str = dialog_manager.dialog_data.get('link_id')
    dialog_manager.dialog_data.clear()
    await session.del_link(id)
    await dialog_manager.switch_to(adminSG.admin_add)


async def admin_add_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    id = get_random_id()
    dialog_manager.dialog_data['link_id'] = id
    await session.add_link(id)
    return {'id': id}


async def admin_menu_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    admins = await session.get_admins()
    text = ''
    for admin in admins:
        text += f'{admin.name}\n'
    return {'admins': text}


async def get_mail(msg: Message, widget: MessageInput, dialog_manager: DialogManager):
    if msg.text:
        dialog_manager.dialog_data['text'] = msg.text
    elif msg.photo:
        dialog_manager.dialog_data['photo'] = msg.photo[0].file_id
        dialog_manager.dialog_data['caption'] = msg.caption
    elif msg.video:
        dialog_manager.dialog_data['video'] = msg.video.file_id
        dialog_manager.dialog_data['caption'] = msg.caption
    else:
        await msg.answer('Что-то пошло не так, пожалуйста попробуйте снова')
    await dialog_manager.switch_to(adminSG.get_time)


async def get_time(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    try:
        time = datetime.datetime.strptime(text, '%H:%M %d.%m')
    except Exception as err:
        print(err)
        await msg.answer('Вы ввели данные не в том формате, пожалуйста попробуйте снова')
        return
    dialog_manager.dialog_data['time'] = text
    await dialog_manager.switch_to(adminSG.get_keyboard)


async def get_mail_keyboard(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    try:
        buttons = text.split('\n')
        keyboard: list[tuple] = [(i.split('-')[0].strip(), i.split('-')[1].strip()) for i in buttons]
    except Exception as err:
        print(err)
        await msg.answer('Вы ввели данные не в том формате, пожалуйста попробуйте снова')
        return
    dialog_manager.dialog_data['keyboard'] = keyboard
    await dialog_manager.switch_to(adminSG.confirm_mail)


async def cancel_malling(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    dialog_manager.dialog_data.clear()
    await dialog_manager.switch_to(adminSG.start)


async def start_malling(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    bot: Bot = dialog_manager.middleware_data.get('bot')
    scheduler: AsyncIOScheduler = dialog_manager.middleware_data.get('scheduler')
    time = dialog_manager.dialog_data.get('time')
    keyboard = dialog_manager.dialog_data.get('keyboard')
    if keyboard:
        keyboard = [InlineKeyboardButton(text=i[0], url=i[1]) for i in keyboard]
    users = await session.get_users()
    if not time:
        if dialog_manager.dialog_data.get('text'):
            text: str = dialog_manager.dialog_data.get('text')
            for user in users:
                try:
                    await bot.send_message(
                        chat_id=user.user_id,
                        text=text.format(name=user.name),
                        reply_markup=InlineKeyboardMarkup(inline_keyboard=[keyboard]) if keyboard else None
                    )
                    if user.active == 0:
                        await session.set_active(user.user_id, 1)
                except Exception as err:
                    print(err)
                    await session.set_active(user.user_id, 0)
        elif dialog_manager.dialog_data.get('caption'):
            caption: str = dialog_manager.dialog_data.get('caption')
            if dialog_manager.dialog_data.get('photo'):
                for user in users:
                    try:
                        await bot.send_photo(
                            chat_id=user.user_id,
                            photo=dialog_manager.dialog_data.get('photo'),
                            caption=caption.format(name=user.name),
                            reply_markup=InlineKeyboardMarkup(inline_keyboard=[keyboard]) if keyboard else None
                        )
                        if user.active == 0:
                            await session.set_active(user.user_id, 1)
                    except Exception as err:
                        print(err)
                        await session.set_active(user.user_id, 0)
            else:
                for user in users:
                    try:
                        await bot.send_video(
                            chat_id=user.user_id,
                            video=dialog_manager.dialog_data.get('video'),
                            caption=caption.format(name=user.name),
                            reply_markup=InlineKeyboardMarkup(inline_keyboard=[keyboard]) if keyboard else None
                        )
                        if user.active == 0:
                            await session.set_active(user.user_id, 1)
                    except Exception as err:
                        print(err)
                        await session.set_active(user.user_id, 0)
    else:
        date = datetime.datetime.strptime(time, '%H:%M %d.%m')
        date = date.replace(year=datetime.datetime.today().year)
        scheduler.add_job(
            func=send_messages,
            args=[bot, session, InlineKeyboardMarkup(inline_keyboard=[keyboard]) if keyboard else None],
            kwargs={
                'text': dialog_manager.dialog_data.get('text'),
                'caption': dialog_manager.dialog_data.get('caption'),
                'photo': dialog_manager.dialog_data.get('photo'),
                'video': dialog_manager.dialog_data.get('video')
            },
            next_run_time=date
        )
    dialog_manager.dialog_data.clear()
    await dialog_manager.switch_to(adminSG.start)


async def tasks_settings_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    settings = await session.get_tasks_settings()
    mode = op_modes.get(settings.mode)
    return {
        'mode': mode,
        'subgram': settings.subgram_slots,
        'flyer': settings.flyer_slots,
        'period': settings.period
    }


async def task_toggle_mode(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    settings = await session.get_tasks_settings()
    modes = list(op_modes.keys())
    for i in range(0, len(modes)):
        if modes[i] == settings.mode:
            try:
                new_mode = modes[i+1]
            except Exception:
                new_mode = modes[0]
            await session.set_tasks_setting_value('mode', new_mode)
            await dialog_manager.update({})
            return


async def task_setting_switcher(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    value = clb.data.split('_')[0]
    dialog_manager.dialog_data['value'] = value
    await dialog_manager.switch_to(adminSG.get_task_setting_value)


async def get_task_setting_value_getter(dialog_manager: DialogManager, **kwargs):
    value = dialog_manager.dialog_data.get('value')
    if value == 'subgram':
        text = 'Введите новое кол-во слотов для subgram'
    elif value == 'flyer':
        text = 'Введите новое кол-во слотов для flyer'
    else:
        text = 'Введите новый период ОП'
    return {
        'text': text
    }


async def get_task_setting_value(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    try:
        value = int(text)
    except Exception:
        await msg.answer('Новое значение должно быть числом, пожалуйста попробуйте снова')
        return
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    value_mode = dialog_manager.dialog_data.get('value')
    if value_mode in ['subgram', 'flyer']:
        value_mode = value_mode + '_slots'
        text = 'Кол-во слотов было обновлено'
    else:
        text = 'Период подписки был обновлен'
    await session.set_tasks_setting_value(value_mode, value)
    await msg.answer(text)
    await dialog_manager.switch_to(adminSG.tasks_settings)


async def save_task_without_link(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    bot: Bot = dialog_manager.middleware_data.get('bot')
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    chat_id = dialog_manager.dialog_data.get('chat_id')
    chat = await bot.get_chat(chat_id)
    await session.add_task(
        chat_id=chat_id,
        name=chat.title,
        link=chat.invite_link,
    )
    await clb.answer('Кнопка на ОП была успешно сохранена')
    dialog_manager.dialog_data.clear()
    await dialog_manager.switch_to(adminSG.task_op_menu)


async def get_task_button_link(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    if len(text.split('/')) <= 1:
        await msg.answer('Вы ввели ссылку не в том формате, пожалуйста попробуйте снова')
        return
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    bot: Bot = dialog_manager.middleware_data.get('bot')
    chat_id = dialog_manager.dialog_data.get('chat_id')
    chat = await bot.get_chat(chat_id)
    await session.add_task(
        chat_id=chat_id,
        name=chat.title,
        link=text,
    )
    await msg.answer('Кнопка на ОП была успешно сохранена')
    dialog_manager.dialog_data.clear()
    await dialog_manager.switch_to(adminSG.task_op_menu)


async def task_op_buttons_switcher(clb: CallbackQuery, widget: Select, dialog_manager: DialogManager, item_id: str):
    dialog_manager.dialog_data['chat_id'] = int(item_id)
    await dialog_manager.switch_to(adminSG.tasks_button_menu)


async def tasks_button_menu_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    chat_id = dialog_manager.dialog_data.get('chat_id')
    button = await session.get_task_by_chat_id(chat_id)
    return {
        'channel_name': button.name,
        'channel_link': button.link
    }


async def del_task_op_channel(clb: CallbackQuery, widget: Button, dialog_manager: DialogManager):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    chat_id = dialog_manager.dialog_data.get('chat_id')
    await session.del_task_channel(chat_id)
    await clb.answer('Канал был успешно удален с ОП')
    dialog_manager.dialog_data.clear()
    await dialog_manager.switch_to(adminSG.task_op_menu)


async def change_task_button_link(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    chat_id = dialog_manager.dialog_data.get('chat_id')
    await session.set_task_button_link(chat_id, link=text)
    await dialog_manager.switch_to(adminSG.tasks_button_menu)


async def task_op_menu_getter(dialog_manager: DialogManager, **kwargs):
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    categories = await session.get_tasks()
    text = ''
    buttons = []
    count = 1
    for category in categories:
        buttons.append((category.name, category.chat_id))
        text += f'{count}: {category.name} - {category.link}\n'
        count += 1
    return {
        'buttons': text,
        'items': buttons
    }


async def get_task_op_channel(msg: Message, widget: ManagedTextInput, dialog_manager: DialogManager, text: str):
    await msg.delete()
    try:
        chat_id = int(text)
    except Exception:
        fragments = text.split('/')
        if len(fragments) <= 1:
            await msg.answer('Отправленное вами сообщение не воспринимается ссылок, пожалуйста попробуйте еще раз')
            return
        chat_id = '@' + fragments[-1]
    try:
        chat = await msg.bot.get_chat(chat_id)
    except Exception:
        await msg.answer('К сожалению такого канала не найдено или вы не добавили бота в канал | чат c '
                         'админскими правами, пожалуйста попробуйте снова')
        return
    session: DataInteraction = dialog_manager.middleware_data.get('session')
    op_channels = await session.get_tasks()
    if chat.id in [channel.chat_id for channel in op_channels]:
        await msg.answer('Этот канал уже добавлен на ОП, чтобы добавить его повторно удалите его')
        return
    dialog_manager.dialog_data['chat_id'] = chat.id
    await dialog_manager.switch_to(adminSG.get_task_button_link)

