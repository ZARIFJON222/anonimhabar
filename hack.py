import asyncio
import logging
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton

# Sozlamalar
API_TOKEN = '8739480628:AAHy34bAHLsft6sJaAerFcNJoKZ6CNFeJTo'
ADMIN_ID = 7958070473
CARD_NUMBER = "9860082595741982"

logging.basicConfig(level=logging.INFO)
bot = Bot(token=API_TOKEN)
dp = Dispatcher()

# Ma'lumotlarni vaqtincha saqlash (Bazaga ulash tavsiya etiladi)
messages_db = [] # {id, from_user, to_user, text, time}

class BotStates(StatesGroup):
    waiting_for_contact_msg = State()
    waiting_for_username = State()
    waiting_for_anon_msg = State()
    waiting_for_edit_msg = State()
    waiting_for_receipt = State()

# --- Klaviaturalar ---
def main_menu():
    kb = [
        [KeyboardButton(text="Bog'lanish"), KeyboardButton(text="Anonim xabar yuborish")],
        [KeyboardButton(text="Kim yozganini bilish")]
    ]
    return ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

def back_menu():
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="Ortga qaytish")]], resize_keyboard=True)

# --- Start komandasi ---
@dp.message(Command("start"))
async def start_handler(message: types.Message):
    await message.answer("Xush kelibsiz! Menudan foydalaning:", reply_markup=main_menu())

# --- Bog'lanish bo'limi ---
@dp.message(F.text == "Bog'lanish")
async def contact_us(message: types.Message, state: FSMContext):
    await state.set_state(BotStates.waiting_for_contact_msg)
    await message.answer("Xabaringizni yozing, u adminga yuboriladi:", reply_markup=back_menu())

@dp.message(BotStates.waiting_for_contact_msg)
async def send_to_admin(message: types.Message, state: FSMContext):
    if message.text == "Ortga qaytish":
        await state.clear()
        return await message.answer("Bosh menu:", reply_markup=main_menu())
    
    await bot.send_message(ADMIN_ID, f"Yangi bog'lanish xabari:\nKimdan: @{message.from_user.username}\nMatn: {message.text}")
    await message.answer("Xabaringiz yuborildi!", reply_markup=main_menu())
    await state.clear()

# --- Anonim xabar yuborish ---
@dp.message(F.text == "Anonim xabar yuborish")
async def start_anon(message: types.Message, state: FSMContext):
    await state.set_state(BotStates.waiting_for_username)
    await message.answer("Kimga yubormoqchisiz? (Username yozing, masalan: @user_name):", reply_markup=back_menu())

@dp.message(BotStates.waiting_for_username)
async def get_target(message: types.Message, state: FSMContext):
    if message.text == "Ortga qaytish":
        await state.clear()
        return await message.answer("Bosh menu:", reply_markup=main_menu())
    
    await state.update_data(target_user=message.text)
    await state.set_state(BotStates.waiting_for_anon_msg)
    await message.answer("Xabaringizni yozing:")

@dp.message(BotStates.waiting_for_anon_msg)
async def preview_msg(message: types.Message, state: FSMContext):
    msg_text = message.text
    await state.update_data(current_msg=msg_text)
    
    preview = f"«<i>{msg_text}</i>»\n\nBot xabarni tahrirlamasligingizga ishonasizmi?"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Yuborish", callback_data="send_anon")],
        [InlineKeyboardButton(text="Tahrirlash", callback_data="edit_anon")]
    ])
    await message.answer(preview, parse_mode="HTML", reply_markup=kb)

@dp.callback_query(F.data == "edit_anon")
async def edit_msg(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(BotStates.waiting_for_edit_msg)
    await callback.message.answer("Tahrirlangan xabarni yuboring:")
    await callback.answer()

@dp.message(BotStates.waiting_for_edit_msg)
async def process_edit(message: types.Message, state: FSMContext):
    await state.update_data(current_msg=message.text)
    preview = f"«<i>{message.text}</i>»\n\nBot xabarni tahrirlamasligingizga ishonasizmi?"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Yuborish", callback_data="send_anon")],
        [InlineKeyboardButton(text="Tahrirlash", callback_data="edit_anon")]
    ])
    await message.answer(preview, parse_mode="HTML", reply_markup=kb)

@dp.callback_query(F.data == "send_anon")
async def final_send(callback: types.CallbackQuery, state: FSMContext):
    data = await state.get_data()
    target = data['target_user'].replace("@", "")
    text = data['current_msg']
    
    # Adminga log yuborish
    log_text = (f"📝 Yangi xabar!\nKimdan: @{callback.from_user.username} (ID: {callback.from_user.id})\n"
                f"Kimga: @{target}\nMatn: {text}")
    await bot.send_message(ADMIN_ID, log_text)
    
    # Bazaga saqlash
    messages_db.append({
        "from": callback.from_user.full_name,
        "from_user": f"@{callback.from_user.username}" if callback.from_user.username else f"tg://user?id={callback.from_user.id}",
        "to": target,
        "text": text
    })
    
    await callback.message.answer("Xabar muvaffaqiyatli yuborildi!", reply_markup=main_menu())
    await state.clear()

# --- To'lov va ma'lumot olish ---
@dp.message(F.text == "Kim yozganini bilish")
async def who_wrote(message: types.Message):
    text = "Bizni qo'llab-quvvatlash va kelajagimizni qurishimiz uchun ehtiyojingiz bo'lsa to'lov qiling."
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="To'lov qilish", callback_data="pay_now")]
    ])
    await message.answer(text, reply_markup=kb)

@dp.callback_query(F.data == "pay_now")
async def pay_info(callback: types.CallbackQuery):
    text = f"Karta raqami: `{CARD_NUMBER}`\n(Ustiga bossangiz nusxalanadi)"
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="To'lov qildim", callback_data="paid")]
    ])
    await callback.message.answer(text, parse_mode="MarkdownV2", reply_markup=kb)

@dp.callback_query(F.data == "paid")
async def request_receipt(callback: types.CallbackQuery, state: FSMContext):
    await state.set_state(BotStates.waiting_for_receipt)
    await callback.message.answer("To'lovni tasdiqlash uchun to'lov chekini (rasm) yuboring:")

@dp.message(BotStates.waiting_for_receipt, F.photo)
async def handle_receipt(message: types.Message, state: FSMContext):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Tasdiqlash ✅", callback_data=f"confirm_{message.from_user.id}")]
    ])
    await bot.send_photo(ADMIN_ID, message.photo[-1].file_id, 
                         caption=f"Foydalanuvchi to'lov qildi: @{message.from_user.username}", 
                         reply_markup=kb)
    await message.answer("Chek qabul qilindi, admin tasdiqlashini kuting.")
    await state.clear()

# --- Admin tasdiqlashi ---
@dp.callback_query(F.data.startswith("confirm_"))
async def admin_confirm(callback: types.CallbackQuery):
    user_id = int(callback.data.split("_")[1])
    
    res_text = "Sizga kelgan xabarlar ro'yxati:\n\n"
    buttons = []
    for i, m in enumerate(messages_db, 1):
        res_text += f"{i}. {m['text']}\n"
        buttons.append(InlineKeyboardButton(text=str(i), callback_data=f"info_{i-1}"))
    
    # Tugmalarni qatorlarga bo'lish
    kb_list = [buttons[i:i + 5] for i in range(0, len(buttons), 5)]
    kb = InlineKeyboardMarkup(inline_keyboard=kb_list)
    
    await bot.send_message(user_id, res_text, reply_markup=kb)
    await callback.answer("Tasdiqlandi!")

@dp.callback_query(F.data.startswith("info_"))
async def show_details(callback: types.CallbackQuery):
    idx = int(callback.data.split("_")[1])
    msg = messages_db[idx]
    
    info = f"Xabar: {msg['text']}\nYuborgan: {msg['from_user']}"
    await callback.message.answer(info)
    await callback.answer()

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())