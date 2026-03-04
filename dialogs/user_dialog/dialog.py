from aiogram.types import ContentType
from aiogram_dialog import Dialog, Window
from aiogram_dialog.widgets.kbd import SwitchTo, Column, Row, Button, Group, Select, Start, Url, ListGroup
from aiogram_dialog.widgets.markup.reply_keyboard import ReplyKeyboardFactory
from aiogram_dialog.widgets.text import Format, Const
from aiogram_dialog.widgets.input import TextInput, MessageInput
from aiogram_dialog.widgets.media import DynamicMedia, StaticMedia

from dialogs.user_dialog import getters

from states.state_groups import startSG, adminSG, SponsorsSG

user_dialog = Dialog(
    Window(
        StaticMedia(
            url='https://i.ibb.co/27tTmNBF/image.png',
            type=ContentType.PHOTO
        ),
        Const('<b>Привет! Я - ГДЗаврик <tg-emoji emoji-id="5460873384390830669">🦖</tg-emoji></b>\n\n'
              '<tg-emoji emoji-id="5238154170174820439">👩‍🎓</tg-emoji> Решаю школьные задачи быстро и без лишней воды.\n'
              '<blockquote>Отправь задание текстом, фото, голосовым или файлом — разберу и объясню шаг за шагом.</blockquote>\n'
              '<b>Поехали? <tg-emoji emoji-id="5253767677670862169">🔜</tg-emoji></b>'),
        Row(
            SwitchTo(Const('🦖 Решить задачу'), id='get_task_switcher', state=startSG.get_task),
            SwitchTo(Const('🖌 Написать сочинение'), id='get_essay_theme', state=startSG.get_essay_theme),
        ),
        Row(
            SwitchTo(Const('🔐 Профиль'), id='profile_switcher', state=startSG.profile),
            SwitchTo(Const('💎 Отключить рекламу'), id='rate_choose_switcher', state=startSG.rate_choose),
        ),
        Column(
            SwitchTo(Const('🧑‍💻 Помощь'), id='help_switcher', state=startSG.help),
            Start(Const('Админ панель'), id='admin', state=adminSG.start, when='admin'),
            Start(Const('Партнерские ссылки'), id='sponsors', state=SponsorsSG.start, when='sponsors'),
        ),
        getter=getters.start_getter,
        markup_factory=ReplyKeyboardFactory(resize_keyboard=True, one_time_keyboard=True),
        state=startSG.start
    ),
    Window(
        Const('<b>Напиши тему сочинения <tg-emoji emoji-id="5226512880362332956">📖</tg-emoji></b>\n\n'
              '<tg-emoji emoji-id="5192825506239616944">✍️</tg-emoji> Подготовлю структурированный и живой текст с аргументами и выводом'),
        TextInput(
            id='get_essay_theme',
            on_success=getters.get_essay_theme
        ),
        SwitchTo(Const('⬅️Назад'), id='back', state=startSG.start),
        state=startSG.get_essay_theme
    ),
    Window(
        Const('<tg-emoji emoji-id="5334882760735598374">📝</tg-emoji> Укажите в каком классе вы учитесь (для определения лексикона)'),
        Group(
            Select(
                Format('{item[0]}'),
                id='choose_class_builder',
                item_id_getter=lambda x: x[1],
                items='items',
                on_click=getters.class_select
            ),
            width=3
        ),
        SwitchTo(Const('⬅️Назад'), id='back_get_essay_theme', state=startSG.get_essay_theme),
        getter=getters.choose_class_getter,
        state=startSG.choose_class
    ),
    Window(
        Const('Укажите тип сочинения:'),
        Group(
            Select(
                Format('{item[0]}'),
                id='choose_essay_type_builder',
                item_id_getter=lambda x: x[1],
                items='items',
                on_click=getters.essay_type_select
            ),
            width=2
        ),
        SwitchTo(Const('⬅️Назад'), id='back_choose_class', state=startSG.choose_class),
        getter=getters.choose_essay_type_getter,
        state=startSG.choose_essay_type
    ),
    Window(
        Const("Напишите 1-2 литературный аргумента в формате:\n<em>Автор1 - Название произведения1"
              "\nАвтор2 - Название произведения2</em>\n\nИли пропустите данный пункт по кнопке ниже:"),
        TextInput(
            id='get_essay_examples',
            on_success=getters.get_essay_examples
        ),
        SwitchTo(Const('Пропустить'), id='skip_essay_examples', state=startSG.get_target_words),
        SwitchTo(Const('⬅️Назад'), id='back_choose_essay_type', state=startSG.choose_essay_type),
        state=startSG.get_essay_examples
    ),
    Window(
        Const('Введите объем слов для сочинения'),
        TextInput(
            id='get_target_words',
            on_success=getters.get_target_words
        ),
        SwitchTo(Const('⬅️Назад'), id='back_get_essay_examples', state=startSG.get_essay_examples),
        state=startSG.get_target_words
    ),
    Window(
        StaticMedia(
            url='https://i.ibb.co/Xr9J7VfN/image.png',
            type=ContentType.PHOTO
        ),
        Const('<b><tg-emoji emoji-id="5177158088314063137">💬</tg-emoji> Отправь задачу в любом формате:</b> '
              'текстом, фото, голосовым или файлом\n\n'
              'Я разберу её шаг за шагом и объясню решение простым языком.\n'
              '<blockquote>Чем точнее условие — тем быстрее и понятнее будет разбор '
              '<tg-emoji emoji-id="5391210243210353922">👍</tg-emoji></blockquote>'),
        MessageInput(
            func=getters.get_task,
            content_types=ContentType.ANY
        ),
        SwitchTo(Const('⬅️Назад'), id='back', state=startSG.start),
        state=startSG.get_task
    ),
    Window(
        Format('{text}'),
        Url(Const('🔗 Поделиться ссылкой'), id='ref_url', url=Format('{ref_url}')),
        Row(
            SwitchTo(Const('🧬 Купить запросы'), id='buy_requests_switcher_profile', state=startSG.buy_requests),
            SwitchTo(Const('💎Купить подписку'), id='buy_sub_switcher_profile', state=startSG.buy_sub),
        ),
        SwitchTo(Const('🐉 Заработать генерации'), id='tasks_switcher_profile', state=startSG.tasks),
        SwitchTo(Const('⬅️Назад'), id='back', state=startSG.start),
        getter=getters.profile_getter,
        state=startSG.profile
    ),
    Window(
        Const('<b>Здесь ты можешь купить запросы, если срочно нужно решить задания (1 запрос = 1 решение)\n'
              'Чем больше запросов покупаешь разом, тем выгоднее!\nА еще выгоднее будет купить подписку и '
              'пользоваться ботом без ограничений!\n</b>'),
        Format('<b>Запросы: {balance}</b>'),
        Group(
            Select(
                Format('{item[0]}'),
                id='buy_requests_builder',
                item_id_getter=lambda x: x[1],
                items='items',
                on_click=getters.buy_request_select
            ),
            width=2
        ),
        SwitchTo(Const('Купить подписку'), id='buy_sub_switcher', state=startSG.buy_sub),
        SwitchTo(Const('⬅️Назад'), id='back', state=startSG.start),
        getter=getters.buy_requests_getter,
        state=startSG.buy_requests
    ),
    Window(
        Const('<b>👑 Премиум подписка</b>\n\n'
              '<b>Безлимитный доступ ко всем функциям</b>\n'
              '• Решай задачи без ограничений\n'
              '• Пиши сочинения без перерывов\n'
              '• Полный доступ без рекламы и ОП\n'
              '• Приоритетная обработка запросов\n\n'
              '<b>Выбери длительность подписки:</b>'),
        Group(
            Select(
                Format('{item[0]}'),
                id='buy_sub_builder',
                item_id_getter=lambda x: x[1],
                items='items',
                on_click=getters.buy_sub_select
            ),
            width=1
        ),
        SwitchTo(Const('⬅️Назад'), id='back', state=startSG.start),
        getter=getters.buy_sub_getter,
        state=startSG.buy_sub
    ),
    Window(
        Const('<b>Хочешь пользоваться ботом без рекламы и подписок на спонсоров?</b>\n'
              'Есть несколько способов:\n\n'
              '<b><tg-emoji emoji-id="5291777219117475052">💎</tg-emoji> 1. Купить запросы</b>\n'
              'Оплачиваешь нужное количество — пользуешься без рекламы.\n\n'
              '<b><tg-emoji emoji-id="5433758796289685818">👑</tg-emoji> 2. Купить подписку (безлимит)</b>\n'
              'Полный доступ без ограничений и рекламы.\n\n'
              '<b><tg-emoji emoji-id="5453957997418004470">👥</tg-emoji> 3. Пригласить друзей</b>\n'
              'За каждого приглашённого друга получаешь бесплатные запросы.\n\n'
              '<b>Выбирай удобный способ и пользуйся ботом без лишнего 🙌</b>'),
        Row(
            SwitchTo(Const('Купить запросы'), id='buy_requests_switcher_rate', state=startSG.buy_requests),
            SwitchTo(Const('Купить подписку'), id='buy_sub_switcher_rate', state=startSG.buy_sub),
        ),
        Column(
            Url(Const('Пригласить друзей'), id='ref_url_rate_choose', url=Format('{ref_url}')),
        ),
        SwitchTo(Const('⬅️Назад'), id='back', state=startSG.start),
        getter=getters.ref_menu_getter,
        state=startSG.rate_choose
    ),
    Window(
        Format('{text}'),
        Column(
            Url(Const('Поделиться ссылкой'), id='ref_url', url=Format('{ref_url}')),
        ),
        SwitchTo(Const('⬅️Назад'), id='back', state=startSG.start),
        getter=getters.ref_menu_getter,
        state=startSG.ref_menu
    ),
    Window(
        Format('{text}'),
        SwitchTo(Const('⬅️Назад'), id='back', state=startSG.start),
        getter=getters.help_getter,
        state=startSG.help
    ),
    Window(
        Format('{text}'),
        Column(
            Url(Const('Пригласить друга'), id='ref_url', url=Format('{ref_url}')),
            SwitchTo(Const('Купить'), id='buy_requests_switcher_enough_balance', state=startSG.buy_requests),
            SwitchTo(Const('Выполнить задание'), id='tasks_switcher', state=startSG.tasks),
        ),
        getter=getters.enough_balance_getter,
        state=startSG.enough_balance
    ),
    Window(
        Format('{text}'),
        Group(
            ListGroup(
                Url(Format('{item[0]}'), url=Format('{item[1]}')),
                id='sub_builder',
                items='items',
                item_id_getter=lambda x: x[2]
            ),
            width=2
        ),
        Button(Const('Проверить подписку'), id='check_sub', on_click=getters.check_sub),
        getter=getters.sub_getter,
        state=startSG.sub
    ),
    Window(
        Format('{text}'),
        Group(
            ListGroup(
                Url(Format('{item[0]}'), url=Format('{item[1]}')),
                id='tasks_builder',
                items='items',
                item_id_getter=lambda x: x[2]
            ),
            width=2,
            when='has_tasks'
        ),
        Button(Const('Проверить подписку'), id='check_tasks', on_click=getters.check_tasks, when='has_tasks'),
        SwitchTo(Const('⬅️ Назад'), id='back_to_start', state=startSG.start),
        getter=getters.tasks_getter,
        state=startSG.tasks
    ),
    Window(
        Const('✅ <b>Инвойс отправлен!</b>\n\n'
              'Проверьте уведомления от Telegram.\n'
              'После успешной оплаты запросы будут добавлены на ваш счет.'),
        SwitchTo(Const('⬅️ Назад в покупки'), id='back_to_buy_requests', state=startSG.buy_requests),
        SwitchTo(Const('🏠 В главное меню'), id='back_to_start_payment_req', state=startSG.start),
        state=startSG.payment_processing_requests
    ),
    Window(
        Const('✅ <b>Инвойс отправлен!</b>\n\n'
              'Проверьте уведомления от Telegram.\n'
              'После успешной оплаты подписка будет активирована.'),
        SwitchTo(Const('⬅️ Назад в подписки'), id='back_to_buy_sub', state=startSG.buy_sub),
        SwitchTo(Const('🏠 В главное меню'), id='back_to_start_payment_sub', state=startSG.start),
        state=startSG.payment_processing_sub
    ),
)
