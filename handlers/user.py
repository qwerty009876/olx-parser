from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardButton
from aiogram.filters import CommandStart, Command
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database import add_subscription, get_subscriptions, delete_subscription

router = Router()


class SearchForm(StatesGroup):
    waiting_for_query = State()


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        f"👋 Привіт, <b>{message.from_user.first_name}</b>!\n\n"
        f"Я моніторю OLX і надсилаю сповіщення про нові оголошення.\n\n"
        f"Доступні команди:\n"
        f"/add — додати пошуковий запит\n"
        f"/list — мої підписки\n"
        f"/stop — зупинити поточну дію"
    )


@router.message(Command("stop"))
async def cmd_stop(message: Message, state: FSMContext):
    current = await state.get_state()
    if current is None:
        await message.answer("Немає активних дій.")
        return
    await state.clear()
    await message.answer("❌ Дію скасовано.")


@router.message(Command("add"))
async def add_sub_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "🔍 Введи пошуковий запит як на OLX:\n\n"
        "<i>Приклади:\n"
        "• ноутбук Львів\n"
        "• iPhone 14\n"
        "• велосипед</i>\n\n"
        "Або /stop щоб скасувати"
    )
    await state.set_state(SearchForm.waiting_for_query)


@router.message(SearchForm.waiting_for_query)
async def add_sub_query(message: Message, state: FSMContext):
    if message.text and message.text.startswith("/"):
        await state.clear()
        await message.answer(
            "❌ Додавання скасовано. Введи /add щоб спробувати знову."
        )
        return

    query = message.text.strip() if message.text else ""

    if len(query) < 2:
        await message.answer("⚠️ Запит занадто короткий, спробуй ще раз:")
        return

    if len(query) > 100:
        await message.answer("⚠️ Запит занадто довгий, спробуй коротше:")
        return

    subs = await get_subscriptions(message.from_user.id)
    for sub in subs:
        if sub["query"].lower() == query.lower():
            await message.answer(
                "⚠️ Ти вже стежиш за цим запитом!\n"
                "Введи /list щоб переглянути підписки."
            )
            await state.clear()
            return

    await add_subscription(message.from_user.id, query)
    await state.clear()

    await message.answer(
        f"✅ Підписку додано!\n\n"
        f"🔍 Запит: <b>{query}</b>\n\n"
        f"Я перевірятиму OLX щохвилини і надсилатиму нові оголошення.\n"
        f"Додати ще? — /add\n"
        f"Переглянути всі — /list"
    )


@router.message(Command("list"))
async def list_subs(message: Message, state: FSMContext):
    await state.clear()

    subs = await get_subscriptions(message.from_user.id)

    if not subs:
        await message.answer(
            "📋 У тебе немає активних підписок.\n"
            "Додай першу командою /add"
        )
        return

    text = "📋 <b>Твої підписки:</b>\n\n"
    builder = InlineKeyboardBuilder()

    for sub in subs:
        text += f"🔍 <b>{sub['query']}</b>\n"
        builder.row(
            InlineKeyboardButton(
                text=f"❌ Видалити «{sub['query']}»",
                callback_data=f"del_{sub['id']}"
            )
        )

    await message.answer(text, reply_markup=builder.as_markup())


@router.callback_query(F.data.startswith("del_"))
async def delete_sub(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    sub_id = int(callback.data.split("_")[1])
    await delete_subscription(sub_id, callback.from_user.id)
    await callback.message.edit_text("✅ Підписку видалено. Введи /list щоб переглянути решту.")
    await callback.answer()

@router.message(F.text == "/help")
async def help_cmd(message: Message):
    await message.answer(
        "ℹ️ <b>Як користуватись ботом:</b>\n\n"
        "1️⃣ Введи /add і вкажи що шукаєш на OLX\n"
        "2️⃣ Бот перевірятиме нові оголошення щохвилини\n"
        "3️⃣ Як тільки зʼявиться щось нове — отримаєш сповіщення\n"
        "4️⃣ Переглянь підписки через /list\n"
        "5️⃣ Там же можна видалити непотрібні\n\n"
        "<i>Можна додати кілька різних запитів одночасно!</i>"
    )