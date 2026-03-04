from aiogram import Router, F, Bot
from aiogram.filters import CommandStart, CommandObject
from aiogram.types import Message, CallbackQuery, PreCheckoutQuery
from aiogram_dialog import DialogManager, StartMode

from database.action_data_class import DataInteraction
from states.state_groups import startSG


user_router = Router()


@user_router.message(CommandStart())
async def start_dialog(msg: Message, dialog_manager: DialogManager, session: DataInteraction, command: CommandObject):
    args = command.args
    referral = None
    link = None
    if args:
        link_ids = await session.get_links()
        ids = [i.link for i in link_ids]
        if args in ids:
            await session.add_admin(msg.from_user.id, msg.from_user.full_name)
            await session.del_link(args)
        if not await session.check_user(msg.from_user.id):
            deeplinks = await session.get_deeplinks()
            deep_list = [i.link for i in deeplinks]
            if args in deep_list:
                await session.add_entry(args)
                link = args
            try:
                args = int(args)
                users = [user.user_id for user in await session.get_users()]
                if args in users:
                    referral = args
                    await session.add_refs(args)
            except Exception as err:
                ...
    await session.add_user(msg.from_user.id, msg.from_user.username if msg.from_user.username else 'Отсутствует',
                           msg.from_user.full_name, msg.from_user.is_premium, referral, link)
    if dialog_manager.has_context():
        await dialog_manager.done()
        try:
            await msg.bot.delete_message(chat_id=msg.from_user.id, message_id=msg.message_id - 1)
        except Exception:
            ...
    await dialog_manager.start(state=startSG.start, mode=StartMode.RESET_STACK)


@user_router.pre_checkout_query()
async def pre_checkout_handler(pre_checkout_query: PreCheckoutQuery):
    await pre_checkout_query.answer(ok=True)


@user_router.message(F.successful_payment)
async def success_payment(msg: Message, session: DataInteraction, dialog_manager: DialogManager):
    rate, rate_id = msg.successful_payment.invoice_payload.split('_')
    user = await session.get_user(msg.from_user.id)
    if rate == 'request':
        request = await session.get_request_rate(int(rate_id))
        await session.add_income(request.cost)
        if user.join:
            await session.update_deeplink_earn(user.join, request.cost)
        if user.referral and request.cost > 50:
            await session.increment_user_value(user.referral, 'balance', 1)

        await session.increment_user_value(msg.from_user.id, 'balance', request.amount)

        await msg.answer('Какое-то сообщение об успешной покупки запросов')
    else:
        sub = await session.get_sub_rate(int(rate_id))
        await session.add_income(sub.cost)
        if user.join:
            await session.update_deeplink_earn(user.join, sub.cost)
        if user.referral and sub.cost > 50:
            await session.increment_user_value(user.referral, 'balance', 1)

        await session.add_user_sub(msg.from_user.id, sub.id, sub.period)
        await session.set_user_value(msg.from_user.id, 'free_gens', sub.amount)
        await session.increment_user_value(msg.from_user.id, 'balance', sub.amount - user.free_gens)

        await msg.answer('Какое-то сообщение об успешной покупки подписки')

