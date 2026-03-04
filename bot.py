import asyncio
import logging
import os
import inspect
import pytz
import datetime

from aiogram import Bot, Dispatcher
from aiogram.types import ErrorEvent
from aiogram.filters import ExceptionTypeFilter
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram_dialog import setup_dialogs
from aiogram_dialog.api.exceptions import UnknownIntent, UnknownState, OutdatedIntent
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from storage.nats_storage import NatsStorage
from utils.start_utils import start_schedulers
from utils.nats_connect import connect_to_nats
from database.build import PostgresBuild
from database.model import Base
from database.action_data_class import setup_tables, DataInteraction
from config_data.config import load_config, Config
from handlers.admin_handlers import admin_router
from handlers.user_handlers import user_router
from dialogs import get_dialogs
from middlewares import TransferObjectsMiddleware, RemindMiddleware


timezone = pytz.timezone('Europe/Moscow')
datetime.datetime.now(timezone)

module_path = inspect.getfile(inspect.currentframe())
module_dir = os.path.realpath(os.path.dirname(module_path))


format = '[{asctime}] #{levelname:8} {filename}:' \
         '{lineno} - {name} - {message}'

logging.basicConfig(
    level=logging.DEBUG,
    format=format,
    style='{'
)


logger = logging.getLogger(__name__)

config: Config = load_config()


async def on_unknown_intent(event: ErrorEvent, **kwargs):
    """Обработка устаревших inline-кнопок после перезапуска бота."""
    logger.warning(f'Unknown intent: {event.exception}')
    if event.update.callback_query:
        await event.update.callback_query.answer(
            '⚠️ Бот был перезапущен. Нажмите /start, чтобы начать заново.',
            show_alert=True,
        )


async def on_unknown_state(event: ErrorEvent, **kwargs):
    """Обработка неизвестного состояния диалога."""
    logger.warning(f'Unknown state: {event.exception}')
    if event.update.callback_query:
        await event.update.callback_query.answer(
            '⚠️ Бот был обновлён. Нажмите /start, чтобы начать заново.',
            show_alert=True,
        )


def _register_dialog_error_handlers(dp: Dispatcher):
    """Регистрация обработчиков ошибок aiogram-dialog на диспетчере."""
    dp.errors.register(on_unknown_intent, ExceptionTypeFilter(UnknownIntent))
    dp.errors.register(on_unknown_intent, ExceptionTypeFilter(OutdatedIntent))
    dp.errors.register(on_unknown_state, ExceptionTypeFilter(UnknownState))


async def main():
    database = PostgresBuild(config.db.dns)
    #await database.drop_tables(Base)
    await database.create_tables(Base)
    session = database.session()
    await setup_tables(session)

    db = DataInteraction(session)

    scheduler: AsyncIOScheduler = AsyncIOScheduler()
    scheduler.start()

    nc, js = await connect_to_nats(servers=config.nats.servers)
    storage: NatsStorage = await NatsStorage(nc=nc, js=js).create_storage()

    await start_schedulers(scheduler, db)

    bot = Bot(token=config.bot.token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dp = Dispatcher()  # storage=storage)

    # подключаем роутеры
    dp.include_routers(admin_router, user_router, *get_dialogs())

    setup_dialogs(dp)

    # подключаем middleware
    dp.update.middleware(TransferObjectsMiddleware())
    dp.update.middleware(RemindMiddleware())
    _register_dialog_error_handlers(dp)

    # запуск
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info('Bot start polling')

    try:
        await dp.start_polling(bot, _session=session, _scheduler=scheduler)
    except Exception as e:
        logger.exception(e)
    finally:
        await nc.close()
        logger.info('Connection closed')


if __name__ == "__main__":
    asyncio.run(main())