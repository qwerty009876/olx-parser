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
        f"👋 Hello, <b>{message.from_user.first_name}</b>!\n\n"
        f"I monitor OLX and send notifications whenever new listings match your search.\n\n"
        f"Available commands:\n"
        f"/add — add a search query\n"
        f"/list — view your subscriptions\n"
        f"/stop — cancel the current action"
    )


@router.message(Command("stop"))
async def cmd_stop(message: Message, state: FSMContext):
    current = await state.get_state()
    if current is None:
        await message.answer("There are no active actions.")
        return
    await state.clear()
    await message.answer("❌ Action canceled.")


@router.message(Command("add"))
async def add_sub_start(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "🔍 Enter a search query just like on OLX:\n\n"
        "<i>Examples:\n"
        "• laptop Lviv\n"
        "• iPhone 14\n"
        "• bicycle</i>\n\n"
        "Or type /stop to cancel."
    )
    await state.set_state(SearchForm.waiting_for_query)


@router.message(SearchForm.waiting_for_query)
async def add_sub_query(message: Message, state: FSMContext):
    if message.text and message.text.startswith("/"):
        await state.clear()
        await message.answer(
            "❌ Subscription creation canceled. Type /add to try again."
        )
        return

    query = message.text.strip() if message.text else ""

    if len(query) < 2:
        await message.answer("⚠️ The search query is too short. Please try again:")
        return

    if len(query) > 100:
        await message.answer("⚠️ The search query is too long. Please use a shorter one:")
        return

    subs = await get_subscriptions(message.from_user.id)
    for sub in subs:
        if sub["query"].lower() == query.lower():
            await message.answer(
                "⚠️ You are already tracking this search query!\n"
                "Use /list to view your subscriptions."
            )
            await state.clear()
            return

    await add_subscription(message.from_user.id, query)
    await state.clear()

    await message.answer(
        f"✅ Subscription added successfully!\n\n"
        f"🔍 Search query: <b>{query}</b>\n\n"
        f"I will check OLX every minute and notify you about new matching listings.\n"
        f"Add another query? — /add\n"
        f"View all subscriptions — /list"
    )


@router.message(Command("list"))
async def list_subs(message: Message, state: FSMContext):
    await state.clear()

    subs = await get_subscriptions(message.from_user.id)

    if not subs:
        await message.answer(
            "📋 You don't have any active subscriptions.\n"
            "Add your first one using /add."
        )
        return

    text = "📋 <b>Your subscriptions:</b>\n\n"
    builder = InlineKeyboardBuilder()

    for sub in subs:
        text += f"🔍 <b>{sub['query']}</b>\n"
        builder.row(
            InlineKeyboardButton(
                text=f"❌ Remove \"{sub['query']}\"",
                callback_data=f"del_{sub['id']}"
            )
        )

    await message.answer(text, reply_markup=builder.as_markup())


@router.callback_query(F.data.startswith("del_"))
async def delete_sub(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    sub_id = int(callback.data.split("_")[1])
    await delete_subscription(sub_id, callback.from_user.id)
    await callback.message.edit_text(
        "✅ Subscription removed successfully. Type /list to view the remaining subscriptions."
    )
    await callback.answer()


@router.message(F.text == "/help")
async def help_cmd(message: Message):
    await message.answer(
        "ℹ️ <b>How to use the bot:</b>\n\n"
        "1️⃣ Type /add and enter what you want to search for on OLX.\n"
        "2️⃣ The bot will check for new listings every minute.\n"
        "3️⃣ As soon as a matching listing appears, you'll receive a notification.\n"
        "4️⃣ View your active subscriptions with /list.\n"
        "5️⃣ You can also remove subscriptions from there.\n\n"
        "<i>You can track multiple search queries at the same time!</i>"
    )