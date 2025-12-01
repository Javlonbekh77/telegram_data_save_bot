import os
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import CommandStart, StateFilter
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram import Router

from db import init_db, add_product, get_all_products, find_product, delete_product

TOKEN = "7783967100:AAGatITLDAxlriKFAqE7vbZmOv5uIGeO_U4"  # TOKENNI SHUYERGA QO'YASIZ

bot = Bot(token=TOKEN)
dp = Dispatcher()

# ------ STATES ------
class AddProduct(StatesGroup):
    barcode = State()
    product_name = State()
    client_name = State()
    client_phone = State()
    telegram_username = State()
    kg = State()
    address = State()
    photo = State()

class FindProduct(StatesGroup):
    barcode = State()


# ------ START ------
@dp.message(CommandStart())
async def start(message: types.Message):
    kb = [
        [types.KeyboardButton(text="➕ Add")],
        [types.KeyboardButton(text="📃 Show All")],
        [types.KeyboardButton(text="🔍 Find")]
    ]
    keyboard = types.ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True)

    await message.answer("📦 Product Management Bot!", reply_markup=keyboard)


# ------ ADD ------
@dp.message(F.text == "➕ Add")
async def add_start(message: types.Message, state: FSMContext):
    await message.answer("Shtrix kodni kiriting:")
    await state.set_state(AddProduct.barcode)


@dp.message(AddProduct.barcode)
async def add_barcode(message: types.Message, state: FSMContext):
    await state.update_data(barcode=message.text)
    await message.answer("Mahsulot nomini kiriting:")
    await state.set_state(AddProduct.product_name)


@dp.message(AddProduct.product_name)
async def add_pname(message: types.Message, state: FSMContext):
    await state.update_data(product_name=message.text)
    await message.answer("Mijoz ism-familyasini kiriting:")
    await state.set_state(AddProduct.client_name)


@dp.message(AddProduct.client_name)
async def add_clientname(message: types.Message, state: FSMContext):
    await state.update_data(client_name=message.text)
    await message.answer("Mijoz telefon raqamini kiriting:")
    await state.set_state(AddProduct.client_phone)


@dp.message(AddProduct.client_phone)
async def add_phone(message: types.Message, state: FSMContext):
    await state.update_data(client_phone=message.text)
    await message.answer("Mijozning telegram usernameni kiriting (masalan: @javlonbekh):")
    await state.set_state(AddProduct.telegram_username)


@dp.message(AddProduct.telegram_username)
async def add_tg(message: types.Message, state: FSMContext):
    await state.update_data(telegram_username=message.text)
    await message.answer("Mahsulot og'irligini (kg) kiriting:")
    await state.set_state(AddProduct.kg)


@dp.message(AddProduct.kg)
async def add_kg(message: types.Message, state: FSMContext):
    await state.update_data(kg=message.text)
    await message.answer("Mahsulot yuboriladigan manzilni kiriting:")
    await state.set_state(AddProduct.address)


@dp.message(AddProduct.address)
async def add_address(message: types.Message, state: FSMContext):
    await state.update_data(address=message.text)
    await message.answer("Mahsulot rasmini yuboring:")
    await state.set_state(AddProduct.photo)


@dp.message(AddProduct.photo, F.photo)
async def add_photo(message: types.Message, state: FSMContext):
    data = await state.get_data()

    photo = message.photo[-1]
    file_path = f"photos/{data['barcode']}.jpg"
    os.makedirs("photos", exist_ok=True)
    await bot.download(photo, destination=file_path)

    add_product((
        data["barcode"],
        data["product_name"],
        data["client_name"],
        data["client_phone"],
        data["telegram_username"],
        data["kg"],
        data["address"],
        file_path
    ))

    await state.clear()
    await message.answer("✅ Mahsulot muvaffaqiyatli qo‘shildi!")


# ------ SHOW ALL ------
@dp.message(F.text == "📃 Show All")
async def show_all(message: types.Message):
    products = get_all_products()

    if not products:
        await message.answer("❌ Hali mahsulotlar yo‘q.")
        return

    for p in products:
        pid, barcode, pname, cname, phone, tuser, kg, addr, photo = p

        caption = (
            f"ID: {pid}\n"
            f"Shtrix: {barcode}\n"
            f"Mahsulot: {pname}\n"
            f"Mijoz: {cname}\n"
            f"Tel: {phone}\n"
            f"Telegram: {tuser}\n"
            f"KG: {kg}\n"
            f"Manzil: {addr}"
        )

        kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="🗑 DELETE", callback_data=f"del_{pid}")]
            ]
        )

        await message.answer_photo(
            types.FSInputFile(photo),
            caption=caption,
            reply_markup=kb,
            parse_mode=None
        )


# ------ DELETE ------
@dp.callback_query(F.data.startswith("del_"))
async def del_item(callback: types.CallbackQuery):
    pid = callback.data.split("_")[1]
    delete_product(pid)
    await callback.message.delete()
    await callback.answer("🗑 O‘chirildi!")


# ------ FIND ------
@dp.message(F.text == "🔍 Find")
async def find_start(message: types.Message, state: FSMContext):
    await message.answer("Shtrix kodni kiriting:")
    await state.set_state(FindProduct.barcode)


@dp.message(FindProduct.barcode)
async def find_do(message: types.Message, state: FSMContext):
    barcode = message.text
    await state.clear()

    p = find_product(barcode)

    if not p:
        await message.answer("❌ Bunday shtrix kod topilmadi!")
        return

    pid, barcode, pname, cname, phone, tuser, kg, addr, photo = p

    caption = (
        f"ID: {pid}\n"
        f"Shtrix: {barcode}\n"
        f"Mahsulot: {pname}\n"
        f"Mijoz: {cname}\n"
        f"Tel: {phone}\n"
        f"Telegram: {tuser}\n"
        f"KG: {kg}\n"
        f"Manzil: {addr}"
    )

    await message.answer_photo(types.FSInputFile(photo), caption=caption, parse_mode=None)


# ------ START BOT ------
if __name__ == "__main__":
    init_db()
    dp.run_polling(bot)
