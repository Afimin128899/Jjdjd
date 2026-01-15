import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.filters import CommandStart
from flyerapi import Flyer

from config import *
from db import pool, init_db
from keyboards import *

bot = Bot(BOT_TOKEN)
dp = Dispatcher()
flyer = Flyer(FLYER_API_KEY)


@dp.message(CommandStart())
async def start(message: types.Message):
    args = message.text.split()
    referrer = int(args[1]) if len(args) > 1 else None

    async with pool.acquire() as conn:
        user = await conn.fetchrow(
            "SELECT * FROM users WHERE user_id=$1",
            message.from_user.id
        )

        if not user:
            await conn.execute(
                """
                INSERT INTO users (user_id, referrer_id)
                VALUES ($1,$2)
                """,
                message.from_user.id,
                referrer if referrer != message.from_user.id else None
            )

    await message.answer(
        "🔒 Для доступа подпишись на каналы и нажми кнопку ниже",
        reply_markup=check_kb()
    )


@dp.callback_query(lambda c: c.data == "check")
async def check_tasks(call: types.CallbackQuery):
    ok = await flyer.check(
        user_id=call.from_user.id,
        language_code=call.from_user.language_code
    )

    if not ok:
        await call.answer("❌ Подписки не выполнены", show_alert=True)
        return

    async with pool.acquire() as conn:
        user = await conn.fetchrow(
            "SELECT referrer_id, ref_rewarded FROM users WHERE user_id=$1",
            call.from_user.id
        )

        await conn.execute(
            "UPDATE users SET access=TRUE WHERE user_id=$1",
            call.from_user.id
        )

        if user["referrer_id"] and not user["ref_rewarded"]:
            await conn.execute(
                "UPDATE users SET stars = stars + 2 WHERE user_id=$1",
                user["referrer_id"]
            )
            await conn.execute(
                "UPDATE users SET ref_rewarded=TRUE WHERE user_id=$1",
                call.from_user.id
            )

    await call.message.edit_text(
        "✅ Доступ открыт",
        reply_markup=menu_kb()
    )


@dp.callback_query(lambda c: c.data == "profile")
async def profile(call: types.CallbackQuery):
    async with pool.acquire() as conn:
        stars = await conn.fetchval(
            "SELECT stars FROM users WHERE user_id=$1",
            call.from_user.id
        )
        refs = await conn.fetchval(
            "SELECT COUNT(*) FROM users WHERE referrer_id=$1",
            call.from_user.id
        )

    await call.message.edit_text(
        f"👤 Профиль\n\n"
        f"⭐ Баланс: {stars}\n"
        f"👥 Рефералы: {refs}\n\n"
        f"🔗 https://t.me/{(await bot.me()).username}?start={call.from_user.id}",
        reply_markup=menu_kb()
    )


@dp.callback_query(lambda c: c.data == "withdraw")
async def withdraw(call: types.CallbackQuery):
    await call.message.edit_text(
        "Выбери сумму вывода:",
        reply_markup=withdraw_kb()
    )


@dp.callback_query(lambda c: c.data.startswith("w_"))
async def withdraw_request(call: types.CallbackQuery):
    amount = int(call.data.split("_")[1])

    async with pool.acquire() as conn:
        stars = await conn.fetchval(
            "SELECT stars FROM users WHERE user_id=$1",
            call.from_user.id
        )

        if stars < amount:
            await call.answer("❌ Недостаточно звёзд", show_alert=True)
            return

        wid = await conn.fetchval(
            "INSERT INTO withdrawals (user_id, amount) VALUES ($1,$2) RETURNING id",
            call.from_user.id, amount
        )

    kb = types.InlineKeyboardMarkup(inline_keyboard=[
        [
            types.InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"ok_{wid}"),
            types.InlineKeyboardButton(text="❌ Отклонить", callback_data=f"no_{wid}")
        ]
    ])

    await bot.send_message(
        ADMIN_ID,
        f"💸 Заявка #{wid}\n👤 {call.from_user.id}\n⭐ {amount}",
        reply_markup=kb
    )

    await call.message.edit_text("⏳ Заявка отправлена админу", reply_markup=menu_kb())


@dp.callback_query(lambda c: c.data.startswith("ok_"))
async def admin_ok(call: types.CallbackQuery):
    wid = int(call.data.split("_")[1])

    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT user_id, amount FROM withdrawals WHERE id=$1",
            wid
        )

        await conn.execute(
            "UPDATE withdrawals SET status='approved' WHERE id=$1",
            wid
        )
        await conn.execute(
            "UPDATE users SET stars = stars - $1 WHERE user_id=$2",
            row["amount"], row["user_id"]
        )

    await bot.send_message(
        row["user_id"],
        f"✅ Вывод {row['amount']} ⭐ подтверждён"
    )
    await call.message.edit_text("✅ Подтверждено")


@dp.callback_query(lambda c: c.data.startswith("no_"))
async def admin_no(call: types.CallbackQuery):
    wid = int(call.data.split("_")[1])

    async with pool.acquire() as conn:
        user_id = await conn.fetchval(
            "SELECT user_id FROM withdrawals WHERE id=$1",
            wid
        )
        await conn.execute(
            "UPDATE withdrawals SET status='declined' WHERE id=$1",
            wid
        )

    await bot.send_message(user_id, "❌ Заявка отклонена")
    await call.message.edit_text("❌ Отклонено")


async def main():
    await init_db()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
