from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def check_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔄 Проверить задания", callback_data="check")]
    ])


def menu_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👤 Профиль", callback_data="profile")],
        [InlineKeyboardButton(text="⭐ Вывод", callback_data="withdraw")]
    ])


def withdraw_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="15 ⭐", callback_data="w_15")],
        [InlineKeyboardButton(text="25 ⭐", callback_data="w_25")],
        [InlineKeyboardButton(text="50 ⭐", callback_data="w_50")],
        [InlineKeyboardButton(text="⬅ Назад", callback_data="back")]
    ])
