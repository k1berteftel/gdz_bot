from aiogram.types import ContentType
from aiogram_dialog import Dialog, Window
from aiogram_dialog.widgets.kbd import SwitchTo, Column, Row, Button, Group, Select, Start, Url, Cancel
from aiogram_dialog.widgets.text import Format, Const
from aiogram_dialog.widgets.input import TextInput, MessageInput
from aiogram_dialog.widgets.media import DynamicMedia

from dialogs.admin_dialog import getters
from states.state_groups import adminSG


admin_dialog = Dialog(
    Window(
        Const('Админ панель'),
        Column(
            Button(Const('📊 Получить статистику'), id='get_static', on_click=getters.get_static),
            SwitchTo(Const('🛫Сделать рассылку'), id='mailing_menu_switcher', state=adminSG.get_mail),
            SwitchTo(Const('Управление тарифами'), id='rates_switcher', state=adminSG.rates),
            SwitchTo(Const('Управление ОП'), id='op_settings_switcher', state=adminSG.op_settings),
            SwitchTo(Const('Управление ОП'), id='tasks_settings_switcher', state=adminSG.tasks_settings),
            SwitchTo(Const('Управление показами'), id='views_switcher', state=adminSG.views),
            SwitchTo(Const('🔗 Управление диплинками'), id='deeplinks_menu_switcher', state=adminSG.deeplinks_menu),
            SwitchTo(Const('👥 Управление админами'), id='admin_menu_switcher', state=adminSG.admin_menu),
            Button(Const('📋Выгрузка базы пользователей'), id='get_users_txt', on_click=getters.get_users_txt),
        ),
        Cancel(Const('Назад'), id='close_admin'),
        state=adminSG.start
    ),
    Window(
        Format('Показы бота:\n {views}'),
        Row(
            SwitchTo(Const('Добавить'), id='get_view_limit_switcher', state=adminSG.get_view_limit),
            SwitchTo(Const('Удалить'), id='del_view_switcher', state=adminSG.del_view),
        ),
        SwitchTo(Const('🔙 Назад'), id='back', state=adminSG.start),
        getter=getters.views_getter,
        state=adminSG.views
    ),
    Window(
        Const('Отправьте условие до которого будет показ'),
        TextInput(
            id='get_view_limit',
            on_success=getters.get_view_limit
        ),
        SwitchTo(Const('♾️'), id='get_view_post', state=adminSG.get_view_post),
        SwitchTo(Const('🔙 Назад'), id='back_views', state=adminSG.views),
        state=adminSG.get_view_limit
    ),
    Window(
        Const('Отправьте рекламный пост для отображения (максимум 1 кнопка)'),
        MessageInput(
            func=getters.get_view_post,
            content_types=ContentType.ANY
        ),
        SwitchTo(Const('🔙 Назад'), id='back_get_view_limit', state=adminSG.get_view_limit),
        state=adminSG.get_view_post
    ),
    Window(
        Const('Выберите показ, который вы хотели бы удалить'),
        Group(
            Select(
                Format('{item[0]}'),
                id='del_view_builder',
                item_id_getter=lambda x: x[1],
                items='items',
                on_click=getters.del_view
            ),
            width=1
        ),
        SwitchTo(Const('🔙 Назад'), id='back_views', state=adminSG.views),
        getter=getters.del_view_getter,
        state=adminSG.del_view
    ),
    Window(
        Format('<b>Настройки ОП</b>\n\nРежим ОП: {mode}\nКол-во слотов Subgram: {subgram}\n'
               'Кол-во слотов Flyer: {flyer}\nПериод проверки ОП: {period}'),
        Column(
            Button(Const('Режим ОП (Subgram|Flayer|Static|Combined'), id='op_mode_toggle', on_click=getters.toggle_mode),
            SwitchTo(Const('Управление ресурсами'), id='op_menu_switcher', state=adminSG.op_menu),
            Button(Const('Кол-во слотов (Subgram)'), id='subgram_setting_switcher', on_click=getters.setting_switcher),
            Button(Const('Кол-во слотов (Flyer)'), id='flyer_setting_switcher', on_click=getters.setting_switcher),
            Button(Const('Период проверки ОП'), id='period_setting_switcher', on_click=getters.setting_switcher),
        ),
        SwitchTo(Const('🔙 Назад'), id='back', state=adminSG.start),
        getter=getters.op_settings_getter,
        state=adminSG.op_settings
    ),
    Window(
        Format('{text}'),
        TextInput(
            id='get_setting_value',
            on_success=getters.get_setting_value
        ),
        SwitchTo(Const('🔙 Назад'), id='back_op_settings', state=adminSG.start),
        getter=getters.get_setting_value_getter,
        state=adminSG.get_setting_value
    ),
    Window(
        Const('🔗 Введите свою ссылку на канал или пропустите этот шаг, '
              'чтобы бот сам подобрал ссылку для канала или чата'),
        TextInput(
            id='get_button_link',
            on_success=getters.get_button_link
        ),
        Button(Const('⏭ Пропустить'), id='continue_no_link', on_click=getters.save_without_link),
        state=adminSG.get_button_link
    ),
    Window(
        Format('📋 *Меню управления ОП*\n\n'
               '📋 *Действующие каналы*:\n\n {buttons}'),
        Column(
            SwitchTo(Const('➕ Добавить канал'), id='get_op_channel_switcher', state=adminSG.get_op_channel),
        ),
        Group(
            Select(
                Format('💼 {item[0]}'),
                id='buttons_builder',
                item_id_getter=lambda x: x[1],
                items='items',
                on_click=getters.op_buttons_switcher
            ),
            width=1
        ),
        SwitchTo(Const('🔙 Назад'), id='back', state=adminSG.start),
        getter=getters.op_menu_getter,
        state=adminSG.op_menu
    ),
    Window(
        Const("Отправьте ссылку канал (если он открытый) или его chat ID если канал закрытый\n\n"
              "<b>❗️Перед этим добавьте бота в канал и назначьте админом, со всеми правами</b>"),
        TextInput(
            id='get_op_chat_id',
            on_success=getters.get_op_channel
        ),
        SwitchTo(Const('Назад'), id='back_op_menu', state=adminSG.op_menu),
        state=adminSG.get_op_channel
    ),
    Window(
        Format('Канал|Чат {channel_name}\nУказанная ссылка на канал|чат: {channel_link}'),
        SwitchTo(Const('Изменить ссылку на канал'), id='change_button_link_switcher', state=adminSG.change_button_link),
        Button(Const('➖Удалить канал с ОП'), id='del_op_channel', on_click=getters.del_op_channel),
        SwitchTo(Const('Назад'), id='back_op_menu', state=adminSG.op_menu),
        getter=getters.button_menu_getter,
        state=adminSG.button_menu
    ),
    Window(
        Const('🔗 Введите новую ссылку для кнопки\n\n'
              '⚠️ <em>Важно: ссылка должна вести на тот же канал, иначе могут возникнуть проблемы с проверкой ОП</em>'),
        TextInput(
            id='change_button_link',
            on_success=getters.change_button_link
        ),
        state=adminSG.change_button_link
    ),
    Window(
        Const('Выберите вид тарифа, который вы хотели бы отредактировать'),
        Column(
            SwitchTo(Const('Запросы'), id='requests_menu_switcher', state=adminSG.requests_menu),
            SwitchTo(Const('Подписки'), id='subs_menu_switcher', state=adminSG.subs_menu),
        ),
        SwitchTo(Const('🔙 Назад'), id='back', state=adminSG.start),
        state=adminSG.rates
    ),
    Window(
        Const('Созданные тарифы на покупку запросов'),
        Format('{rates}'),
        Column(
            SwitchTo(Const('Добавить тариф'), id='get_request_amount_switcher', state=adminSG.get_request_amount),
            SwitchTo(Const('Удалить тариф'), id='del_request_rate_switcher', state=adminSG.del_request),
        ),
        SwitchTo(Const('🔙 Назад'), id='back_rates', state=adminSG.rates),
        getter=getters.requests_menu_getter,
        state=adminSG.requests_menu
    ),
    Window(
        Const('Введите кол-во запросов для тарифа'),
        TextInput(
            id='get_request_amount',
            on_success=getters.get_request_amount
        ),
        SwitchTo(Const('🔙 Назад'), id='back_requests_menu', state=adminSG.requests_menu),
        state=adminSG.get_request_amount
    ),
    Window(
        Const('Введите стоимость в ⭐️ для данного тарифа'),
        TextInput(
            id='get_request_cost',
            on_success=getters.get_request_cost
        ),
        SwitchTo(Const('🔙 Назад'), id='back_get_request_amount', state=adminSG.get_request_amount),
        state=adminSG.get_request_cost
    ),
    Window(
        Const('Нажмите на тариф, который вы хотели бы удалить'),
        Group(
            Select(
                Format('{item[0]}'),
                id='del_request_builder',
                item_id_getter=lambda x: x[1],
                items='items',
                on_click=getters.del_request
            ),
            width=1
        ),
        SwitchTo(Const('🔙 Назад'), id='back_requests_menu', state=adminSG.requests_menu),
        getter=getters.del_request_getter,
        state=adminSG.del_request
    ),
    Window(
        Const('Созданные тарифы на покупку подписок'),
        Format('{rates}'),
        Column(
            SwitchTo(Const('Добавить тариф'), id='get_sub_amount_switcher', state=adminSG.get_sub_amount),
            SwitchTo(Const('Удалить тариф'), id='del_sub_rate_switcher', state=adminSG.del_sub),
        ),
        SwitchTo(Const('🔙 Назад'), id='back_rates', state=adminSG.rates),
        getter=getters.subs_menu_getter,
        state=adminSG.subs_menu
    ),
    Window(
        Const('Введите кол-во запросов выдаваемых в день для тарифа'),
        TextInput(
            id='get_sub_amount',
            on_success=getters.get_sub_amount
        ),
        SwitchTo(Const('🔙 Назад'), id='back_subs_menu', state=adminSG.subs_menu),
        state=adminSG.get_sub_amount
    ),
    Window(
        Const('Введите стоимость в ⭐️ для данного тарифа'),
        TextInput(
            id='get_sub_cost',
            on_success=getters.get_sub_cost
        ),
        SwitchTo(Const('🔙 Назад'), id='back_get_sub_amount', state=adminSG.get_sub_amount),
        state=adminSG.get_sub_cost
    ),
    Window(
        Const('Введите период подписки для данного тарифа (в днях)'),
        TextInput(
            id='get_sub_period',
            on_success=getters.get_sub_period
        ),
        SwitchTo(Const('🔙 Назад'), id='back_get_sub_cost', state=adminSG.get_sub_cost),
        state=adminSG.get_sub_period
    ),
    Window(
        Const('Нажмите на тариф, который вы хотели бы удалить'),
        Group(
            Select(
                Format('{item[0]}'),
                id='del_sub_builder',
                item_id_getter=lambda x: x[1],
                items='items',
                on_click=getters.del_sub
            ),
            width=1
        ),
        SwitchTo(Const('🔙 Назад'), id='back_subs_menu', state=adminSG.subs_menu),
        getter=getters.del_sub_getter,
        state=adminSG.del_sub
    ),
    Window(
        Format('🔗 *Меню управления диплинками*'),
        Column(
            Select(
                Format('{item[0]}'),
                id='deeplinks_menu_builder',
                item_id_getter=lambda x: x[1],
                items='items',
                on_click=getters.deeplink_choose
            ),
        ),
        Row(
            Button(Const('◀️'), id='back_deeplinks_pager', on_click=getters.deeplinks_pager, when='not_first'),
            Button(Format('{page}'), id='deeplinks_pager', when='deeplinks'),
            Button(Const('▶️'), id='next_deeplinks_pager', on_click=getters.deeplinks_pager, when='not_last')
        ),
        SwitchTo(Const('➕ Добавить диплинк'), id='add_deeplink', state=adminSG.get_deeplink_name),
        SwitchTo(Const('🔙 Назад'), id='back', state=adminSG.start),
        getter=getters.deeplinks_menu_getter,
        state=adminSG.deeplinks_menu
    ),
    Window(
        Const('Введите название для данной ссылки'),
        TextInput(
            id='get_link_name',
            on_success=getters.get_deeplink_name
        ),
        SwitchTo(Const('🔙 Назад'), id='back_deeplinks_menu', state=adminSG.deeplink_menu),
        state=adminSG.get_deeplink_name
    ),
    Window(
        Const("Выберите делитель для ссылки"),
        Group(
            Button(Const('1.05'), id='05_divider_choose', on_click=getters.divider_choose),
            Button(Const('1.10'), id='10_divider_choose', on_click=getters.divider_choose),
            Button(Const('1.15'), id='15_divider_choose', on_click=getters.divider_choose),
            Button(Const('1.20'), id='20_divider_choose', on_click=getters.divider_choose),
            Button(Const('Не делить'), id='no_divider_choose', on_click=getters.divider_choose),
            width=2
        ),
        SwitchTo(Const('🔙 Назад'), id='back_get_deeplink_name', state=adminSG.get_deeplink_name),
        state=adminSG.choose_deeplink_divider
    ),
    Window(
        Format('{text}'),
        Column(
            Button(Const('🗑Удалить диплинк'), id='del_deeplink', on_click=getters.del_deeplink),
        ),
        SwitchTo(Const('🔙 Назад'), id='back_deeplinks_menu', state=adminSG.deeplinks_menu),
        getter=getters.deeplink_menu_getter,
        state=adminSG.deeplink_menu
    ),
    Window(
        Format('👥 *Меню управления администраторами*\n\n {admins}'),
        Column(
            SwitchTo(Const('➕ Добавить админа'), id='add_admin_switcher', state=adminSG.admin_add),
            SwitchTo(Const('❌ Удалить админа'), id='del_admin_switcher', state=adminSG.admin_del)
        ),
        SwitchTo(Const('🔙 Назад'), id='back', state=adminSG.start),
        getter=getters.admin_menu_getter,
        state=adminSG.admin_menu
    ),
    Window(
        Const('👤 Выберите пользователя, которого хотите сделать админом\n'
              '⚠️ Ссылка одноразовая и предназначена для добавления только одного админа'),
        Column(
            Url(Const('🔗 Добавить админа (ссылка)'), id='add_admin',
                url=Format('http://t.me/share/url?url=https://t.me/gdzavrikbot?start={id}')),  # поменять ссылку
            Button(Const('🔄 Создать новую ссылку'), id='new_link_create', on_click=getters.refresh_url),
            SwitchTo(Const('🔙 Назад'), id='back_admin_menu', state=adminSG.admin_menu)
        ),
        getter=getters.admin_add_getter,
        state=adminSG.admin_add
    ),
    Window(
        Const('❌ Выберите админа для удаления'),
        Group(
            Select(
                Format('👤 {item[0]}'),
                id='admin_del_builder',
                item_id_getter=lambda x: x[1],
                items='items',
                on_click=getters.del_admin
            ),
            width=1
        ),
        SwitchTo(Const('🔙 Назад'), id='back_admin_menu', state=adminSG.admin_menu),
        getter=getters.admin_del_getter,
        state=adminSG.admin_del
    ),
    Window(
        Const('Введите сообщение которое вы хотели бы разослать\n\n<b>Предлагаемый макросы</b>:'
              '\n{name} - <em>полное имя пользователя</em>'),
        MessageInput(
            content_types=ContentType.ANY,
            func=getters.get_mail
        ),
        SwitchTo(Const('Назад'), id='back', state=adminSG.start),
        state=adminSG.get_mail
    ),
    Window(
        Const('Введите дату и время в которое сообщение должно отправиться всем юзерам в формате '
              'час:минута:день:месяц\n Например: 18:00 10.02 (18:00 10-ое февраля)'),
        TextInput(
            id='get_time',
            on_success=getters.get_time
        ),
        SwitchTo(Const('Продолжить без отложки'), id='get_keyboard_switcher', state=adminSG.get_keyboard),
        SwitchTo(Const('Назад'), id='back_get_mail', state=adminSG.get_mail),
        state=adminSG.get_time
    ),
    Window(
        Const('Введите кнопки которые будут крепиться к рассылаемому сообщению\n'
              'Введите кнопки в формате:\n кнопка1 - ссылка1\nкнопка2 - ссылка2'),
        TextInput(
            id='get_mail_keyboard',
            on_success=getters.get_mail_keyboard
        ),
        SwitchTo(Const('Продолжить без кнопок'), id='confirm_mail_switcher', state=adminSG.confirm_mail),
        SwitchTo(Const('Назад'), id='back_get_time', state=adminSG.get_time),
        state=adminSG.get_keyboard
    ),
    Window(
        Const('Вы подтверждаете рассылку сообщения'),
        Row(
            Button(Const('Да'), id='start_malling', on_click=getters.start_malling),
            Button(Const('Нет'), id='cancel_malling', on_click=getters.cancel_malling),
        ),
        SwitchTo(Const('Назад'), id='back_get_keyboard', state=adminSG.get_keyboard),
        state=adminSG.confirm_mail
    ),
    Window(
        Format('<b>Настройки ОП</b>\n\nРежим ОП: {mode}\nКол-во слотов Subgram: {subgram}\n'
               'Кол-во слотов Flyer: {flyer}\nПериод проверки ОП: {period}'),
        Column(
            Button(Const('Режим ОП (Subgram|Flayer|Static|Combined'), id='task_op_mode_toggle',
                   on_click=getters.task_toggle_mode),
            SwitchTo(Const('Управление ресурсами'), id='task_op_menu_switcher', state=adminSG.task_op_menu),
            Button(Const('Кол-во слотов (Subgram)'), id='subgram_task_setting_switcher', on_click=getters.task_setting_switcher),
            Button(Const('Кол-во слотов (Flyer)'), id='flyer_task_setting_switcher', on_click=getters.task_setting_switcher),
            Button(Const('Период проверки ОП'), id='period_task_setting_switcher', on_click=getters.task_setting_switcher),
        ),
        SwitchTo(Const('🔙 Назад'), id='back', state=adminSG.start),
        getter=getters.tasks_settings_getter,
        state=adminSG.tasks_settings
    ),
    Window(
        Format('{text}'),
        TextInput(
            id='get_task_setting_value',
            on_success=getters.get_setting_value
        ),
        SwitchTo(Const('🔙 Назад'), id='back_task_settings', state=adminSG.tasks_settings),
        getter=getters.get_task_setting_value_getter,
        state=adminSG.get_task_setting_value
    ),
    Window(
        Format('📋 *Меню управления ОП*\n\n'
               '📋 *Действующие каналы*:\n\n {buttons}'),
        Column(
            SwitchTo(Const('➕ Добавить канал'), id='get_task_op_channel_switcher', state=adminSG.get_task_op_channel),
        ),
        Group(
            Select(
                Format('💼 {item[0]}'),
                id='task_buttons_builder',
                item_id_getter=lambda x: x[1],
                items='items',
                on_click=getters.task_op_buttons_switcher
            ),
            width=1
        ),
        SwitchTo(Const('🔙 Назад'), id='back_task_settings', state=adminSG.tasks_settings),
        getter=getters.task_op_menu_getter,
        state=adminSG.task_op_menu
    ),
    Window(
        Const("Отправьте ссылку канал (если он открытый) или его chat ID если канал закрытый\n\n"
              "<b>❗️Перед этим добавьте бота в канал и назначьте админом, со всеми правами</b>"),
        TextInput(
            id='get_task_op_chat_id',
            on_success=getters.get_task_op_channel
        ),
        SwitchTo(Const('Назад'), id='back_task_op_menu', state=adminSG.task_op_menu),
        state=adminSG.get_task_op_channel
    ),
    Window(
        Const('🔗 Введите свою ссылку на канал или пропустите этот шаг, '
              'чтобы бот сам подобрал ссылку для канала или чата'),
        TextInput(
            id='get_task_button_link',
            on_success=getters.get_task_button_link
        ),
        Button(Const('⏭ Пропустить'), id='continue_task_no_link', on_click=getters.save_task_without_link),
        state=adminSG.get_task_button_link
    ),
    Window(
        Format('Канал|Чат {channel_name}\nУказанная ссылка на канал|чат: {channel_link}'),
        SwitchTo(Const('Изменить ссылку на канал'), id='change_task_button_link_switcher', state=adminSG.change_task_button_link),
        Button(Const('➖Удалить канал с ОП'), id='del_task_op_channel', on_click=getters.del_task_op_channel),
        SwitchTo(Const('Назад'), id='back_task_op_menu', state=adminSG.task_op_menu),
        getter=getters.tasks_button_menu_getter,
        state=adminSG.tasks_button_menu
    ),
    Window(
        Const('🔗 Введите новую ссылку для кнопки\n\n'
              '⚠️ <em>Важно: ссылка должна вести на тот же канал, иначе могут возникнуть проблемы с проверкой ОП</em>'),
        TextInput(
            id='change_task_button_link',
            on_success=getters.change_task_button_link
        ),
        state=adminSG.change_task_button_link
    ),
)