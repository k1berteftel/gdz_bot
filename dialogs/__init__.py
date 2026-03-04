from dialogs.user_dialog.dialog import user_dialog
from dialogs.admin_dialog.dialog import admin_dialog
from dialogs.sponsors_dialog.dialog import sponsor_dialog


def get_dialogs():
    return [user_dialog, sponsor_dialog, admin_dialog]