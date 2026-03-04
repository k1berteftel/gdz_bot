from aiogram.fsm.state import State, StatesGroup

# Обычная группа состояний


class startSG(StatesGroup):
    start = State()

    get_task = State()

    get_essay_theme = State()
    choose_class = State()
    choose_essay_type = State()
    get_essay_examples = State()
    get_target_words = State()

    profile = State()

    rate_choose = State()
    ref_menu = State()
    buy_requests = State()
    buy_sub = State()
    payment_processing_requests = State()
    payment_processing_sub = State()

    help = State()

    enough_balance = State()

    tasks = State()

    sub = State()


class adminSG(StatesGroup):
    start = State()

    get_mail = State()
    get_time = State()
    get_keyboard = State()
    confirm_mail = State()

    views = State()
    get_view_limit = State()
    get_view_post = State()
    del_view = State()

    op_settings = State()
    get_setting_value = State()
    op_menu = State()
    get_op_channel = State()
    get_button_link = State()
    button_menu = State()
    change_button_text = State()
    change_button_link = State()

    deeplinks_menu = State()
    get_deeplink_name = State()
    choose_deeplink_divider = State()
    deeplink_menu = State()

    admin_menu = State()
    admin_del = State()
    admin_add = State()

    rates = State()

    requests_menu = State()
    get_request_amount = State()
    get_request_cost = State()
    del_request = State()

    subs_menu = State()
    get_sub_amount = State()
    get_sub_cost = State()
    get_sub_period = State()
    del_sub = State()

    tasks_settings = State()
    get_task_setting_value = State()
    task_op_menu = State()
    get_task_op_channel = State()
    get_task_button_link = State()
    tasks_button_menu = State()
    change_task_button_link = State()


class SponsorsSG(StatesGroup):
    start = State()
    link_menu = State()
    get_link_name = State()

