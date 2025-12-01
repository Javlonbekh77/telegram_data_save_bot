import sqlite3
from aiogram import Bot, Dispatcher, types, F
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.filters import Command
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
import os

API_TOKEN = "7783967100:AAGatITLDAxlriKFAqE7vbZmOv5uIGeO_U4"

bot = Bot(token=API_TOKEN)
dp = Dispatcher(storage=MemoryStorage())

# --- Database ---
DB_FILE = "products.db"
conn = sqlite3.connect(DB_FILE)
cur = conn.cursor()
cur.execute("""
CREATE TABLE IF NOT EXISTS products(
    barcode TEXT PRIMARY KEY,
    photo TEXT,
    weight TEXT,
    address TEXT,
    client TEXT,
    product_name TEXT,
    client_phone TEXT,
    telegram_username TEXT
)
""")
conn.commit()

# --- FSM for Add ---
class AddProduct(StatesGroup):
    barcode = State()
    photo = State()
    weight = State()
    address = State()
    client = State()
    product_name = State()
    client_phone = State()
    telegram_username = State()

# --- Main Menu ---
menu_kb = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton("Add"), KeyboardButton("Show All"), KeyboardButton("Find")]
    ],
    resize_keyboard=True
)

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer("Welcome! Choose an option:", reply_markup=menu_kb)

# --- Add Flow ---
@dp.message(F.text == "Add")
async def add_start(message: types.Message, state: FSMContext):
    await message.answer("Enter barcode:")
    await state.set_state(AddProduct.barcode)

@dp.message(AddProduct.barcode)
async def add_barcode(message: types.Message, state: FSMContext):
    await state.update_data(barcode=message.text)
    await message.answer("Send photo (file_id or url):")
    await state.set_state(AddProduct.photo)

@dp.message(AddProduct.photo)
async def add_photo(message: types.Message, state: FSMContext):
    photo_id = message.photo[-1].file_id if message.photo else message.text
    await state.update_data(photo=photo_id)
    await message.answer("Enter weight:")
    await state.set_state(AddProduct.weight)

@dp.message(AddProduct.weight)
async def add_weight(message: types.Message, state: FSMContext):
    await state.update_data(weight=message.text)
    await message.answer("Enter address:")
    await state.set_state(AddProduct.address)

@dp.message(AddProduct.address)
async def add_address(message: types.Message, state: FSMContext):
    await state.update_data(address=message.text)
    await message.answer("Enter client name:")
    await state.set_state(AddProduct.client)

@dp.message(AddProduct.client)
async def add_client(message: types.Message, state: FSMContext):
    await state.update_data(client=message.text)
    await message.answer("Enter product name:")
    await state.set_state(AddProduct.product_name)

@dp.message(AddProduct.product_name)
async def add_product_name(message: types.Message, state: FSMContext):
    await state.update_data(product_name=message.text)
    await message.answer("Enter client phone:")
    await state.set_state(AddProduct.client_phone)

@dp.message(AddProduct.client_phone)
async def add_client_phone(message: types.Message, state: FSMContext):
    await state.update_data(client_phone=message.text)
    await message.answer("Enter telegram username:")
    await state.set_state(AddProduct.telegram_username)

@dp.message(AddProduct.telegram_username)
async def add_telegram(message: types.Message, state: FSMContext):
    data = await state.get_data()
    cur.execute("""
        INSERT OR REPLACE INTO products
        (barcode, photo, weight, address, client, product_name, client_phone, telegram_username)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data["barcode"], data["photo"], data["weight"], data["address"],
        data["client"], data["product_name"], data["client_phone"], data["telegram_username"]
    ))
    conn.commit()
    await message.answer("Product added successfully!")
    await state.clear()
    
# --- Show All ---
@dp.message(F.text == "Show All")
async def show_all(message: types.Message):
    cur.execute("SELECT * FROM products")
    rows = cur.fetchall()
    if not rows:
        await message.answer("No products found.")
        return
    for row in rows:
        barcode, photo, weight, address, client, product_name, client_phone, telegram_username = row
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton("Delete", callback_data=f"delete|{barcode}")]
        ])
        text = f"""
📦 Product: {product_name}
🆔 Barcode: {barcode}
👤 Client: {client}
📞 Phone: {client_phone}
💬 Telegram: {telegram_username}
⚖ Weight: {weight}
🏠 Address: {address}
"""
        await message.answer_photo(photo=photo, caption=text, reply_markup=kb)

# --- Delete ---
@dp.callback_query(F.data.startswith("delete|"))
async def delete_product(call: types.CallbackQuery):
    barcode = call.data.split("|")[1]
    cur.execute("DELETE FROM products WHERE barcode=?", (barcode,))
    conn.commit()
    await call.message.edit_caption(f"{call.message.caption}\n\n❌ Deleted.")
    await call.answer("Deleted!")

# --- Find ---
@dp.message(F.text == "Find")
async def find_start(message: types.Message, state: FSMContext):
    await message.answer("Enter barcode to find:")
    await state.set_state("find_barcode")

@dp.message(F.state == "find_barcode")
async def find_barcode(message: types.Message, state: FSMContext):
    cur.execute("SELECT * FROM products WHERE barcode=?", (message.text,))
    row = cur.fetchone()
    if not row:
        await message.answer("Product not found.")
        await state.clear()
        return
    barcode, photo, weight, address, client, product_name, client_phone, telegram_username = row
    text = f"""
📦 Product: {product_name}
🆔 Barcode: {barcode}
👤 Client: {client}
📞 Phone: {client_phone}
💬 Telegram: {telegram_username}
⚖ Weight: {weight}
🏠 Address: {address}
"""
    await message.answer_photo(photo=row[1], caption=text)
    await state.clear()

if __name__ == "__main__":
    import asyncio
    asyncio.run(dp.start_polling(bot))

