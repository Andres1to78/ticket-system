from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, InputMediaPhoto, InputMediaVideo
import asyncio
import logging
from datetime import datetime
from collections import defaultdict
import json
import os

TOKEN = "your tocken"
SUPPORT_CHAT_ID = "your chat id"
ADMIN_IDS = [admins ids]
TASK_FILE = "tasks.json"
COUNTER_FILE = "counter.json"

bot = Bot(token=TOKEN)
dp = Dispatcher()

logging.basicConfig(level=logging.INFO)

# Главное меню
user_kb = types.ReplyKeyboardMarkup(
    keyboard=[
        [types.KeyboardButton(text="Найчастіші питання ❓")],
        [types.KeyboardButton(text="Повідомити про проблему 🚨")]
    ],
    resize_keyboard=True
)
admin_kb = types.ReplyKeyboardMarkup(
    keyboard=[
        [types.KeyboardButton(text="Найчастіші питання ❓")],
        [types.KeyboardButton(text="Повідомити про проблему 🚨")],
        [types.KeyboardButton(text="Статистика 📊")]
    ],
    resize_keyboard=True
)
back_button = [types.KeyboardButton(text="⬅️ Назад")]

# FAQ
FAQ = {
    "Не працює інтернет 🌐": "1. Перевірте надійність підключення кабелю \n2. Зателефонуйте в підтримку",
    "Глючить принтер 🖨": "1. Перевірте підключення\n2. Перезавантажте принтер\n3. Оновіть драйвери",
    "Полосить принтер 🖨": "1. Перевірте наявність фарб/чорнил принтера\n2. Якщо фарба є -> Зайдіть в утиліту принтера\n3. Для цього зайдіть у параметри -> Bluetooth та пристрої -> виберіть свій принтер -> натисніть налаштування друку -> виберіть сервіс -> прочищення друкувальної головки -> якщо не допомогло -> Глибоке очищення",
}

OFFICES = [" 1 ", "3", "2", "4", "5", "6", "7" ]
PROBLEM_TYPES = ["Техніка 🖥", "Програми 💾", "Інтернет 🌐", "Принтер 🖨 ", "Інше ❓"]
PRIORITIES = ["🔴 Високий", "🟡 Середній", "🟢 Низькій"]"

TASK_STATUSES = {
    "new": "🆕 Нова",
    "in_progress": "🔄 В процесі",
    "completed": "✅ Виконана",
    "rejected": "❌ Відхилено"
}

user_data = {}
tasks = {}
task_counters = defaultdict(int)
task_number = 0

# Загрузка данных
if os.path.exists(TASK_FILE):
    with open(TASK_FILE, "r", encoding="utf-8") as f:
        tasks = json.load(f)
if os.path.exists(COUNTER_FILE):
    with open(COUNTER_FILE, "r", encoding="utf-8") as f:
        task_number = json.load(f).get("task_number", 0)

def get_task_kb(task_id):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Взяти в работу", callback_data=f"take_{task_id}"),
         InlineKeyboardButton(text="Виконано", callback_data=f"complete_{task_id}")],
        [InlineKeyboardButton(text="Відхилити", callback_data=f"reject_{task_id}"),
         InlineKeyboardButton(text="📊 Статистика", callback_data="show_stats")]
    ])

def get_send_kb():
    return types.ReplyKeyboardMarkup(
        keyboard=[[types.KeyboardButton(text="Відправити задачу ✅"), types.KeyboardButton(text="⬅️ Назад")]],
        resize_keyboard=True
    )

def save_tasks():
    with open(TASK_FILE, "w", encoding="utf-8") as f:
        json.dump(tasks, f, ensure_ascii=False, indent=2)

def save_counter():
    with open(COUNTER_FILE, "w", encoding="utf-8") as f:
        json.dump({"task_number": task_number}, f)

# Старт
@dp.message(Command("start"))
async def start(message: types.Message):
    kb = admin_kb if message.from_user.id in ADMIN_IDS else user_kb
    await message.answer("Привіт! Чим можу допомогти?", reply_markup=kb)

# FAQ меню
@dp.message(lambda m: m.text == "Найчастіші питання ❓")
async def show_faq_menu(message: types.Message):
    buttons = [[types.KeyboardButton(text=q)] for q in FAQ]
    buttons.append(back_button)
    await message.answer("Виберіть питання:", reply_markup=types.ReplyKeyboardMarkup(keyboard=buttons, resize_keyboard=True))

@dp.message(lambda m: m.text in FAQ)
async def answer_faq(message: types.Message):
    kb = admin_kb if message.from_user.id in ADMIN_IDS else user_kb
    await message.answer(f"❓ Питання: {message.text}\n\n💡 Решение:\n{FAQ[message.text]}", reply_markup=kb)

# Сообщение о проблеме
@dp.message(lambda m: m.text == "Повідомити про проблему 🚨")
async def report_problem(message: types.Message):
    office_buttons = [[types.KeyboardButton(text=office) for office in row] for row in [OFFICES[i:i+2] for i in range(0, len(OFFICES), 2)]]
    office_buttons.append(back_button)
    await message.answer("Виберіть ваш офис:", reply_markup=types.ReplyKeyboardMarkup(keyboard=office_buttons, resize_keyboard=True))
    user_data[message.from_user.id] = {
        'username': message.from_user.username or message.from_user.full_name,
        'step': 'waiting_office',
        'attachments': [],
        'text': "",
        'priority': None
    }

@dp.message(lambda m: m.from_user.id in user_data and user_data[m.from_user.id]['step'] == 'waiting_office')
async def get_office(message: types.Message):
    if message.text == "⬅️ Назад":
        user_data.pop(message.from_user.id, None)
        kb = admin_kb if message.from_user.id in ADMIN_IDS else user_kb
        await message.answer("Ви повернулись у головне меню.", reply_markup=kb)
        return
    if message.text not in OFFICES:
        await message.answer("Выберіть офис зі списку або натисніть '⬅️ Назад'.")
        return
    user_data[message.from_user.id]['office'] = message.text
    user_data[message.from_user.id]['step'] = 'waiting_problem_type'
    problem_buttons = [[types.KeyboardButton(text=p) for p in row] for row in [PROBLEM_TYPES[i:i+2] for i in range(0, len(PROBLEM_TYPES), 2)]]
    problem_buttons.append(back_button)
    await message.answer("Виберіть тип проблеми:", reply_markup=types.ReplyKeyboardMarkup(keyboard=problem_buttons, resize_keyboard=True))

@dp.message(lambda m: m.from_user.id in user_data and user_data[m.from_user.id]['step'] == 'waiting_problem_type')
async def get_problem_type(message: types.Message):
    if message.text == "⬅️ Назад":
        user_data[message.from_user.id]['step'] = 'waiting_office'
        office_buttons = [[types.KeyboardButton(text=office) for office in row] for row in [OFFICES[i:i+2] for i in range(0, len(OFFICES), 2)]]
        office_buttons.append(back_button)
        await message.answer("Виберіть ваш офис:", reply_markup=types.ReplyKeyboardMarkup(keyboard=office_buttons, resize_keyboard=True))
        return
    if message.text not in PROBLEM_TYPES:
        await message.answer("Виберіть тип проблеми зі списку або натисніть '⬅️ Назад'.")
        return
    user_data[message.from_user.id]['problem_type'] = message.text
    user_data[message.from_user.id]['step'] = 'waiting_priority'
    priority_buttons = [[types.KeyboardButton(text=p)] for p in PRIORITIES] + [back_button]
    await message.answer("Виберіть пріорітет задачи:", reply_markup=types.ReplyKeyboardMarkup(keyboard=priority_buttons, resize_keyboard=True))

@dp.message(lambda m: m.from_user.id in user_data and user_data[m.from_user.id]['step'] == 'waiting_priority')
async def get_priority(message: types.Message):
    if message.text == "⬅️ Назад":
        user_data[message.from_user.id]['step'] = 'waiting_problem_type'
        problem_buttons = [[types.KeyboardButton(text=p) for p in row] for row in [PROBLEM_TYPES[i:i+2] for i in range(0, len(PROBLEM_TYPES), 2)]]
        problem_buttons.append(back_button)
        await message.answer("Виберіть тип проблеми:", reply_markup=types.ReplyKeyboardMarkup(keyboard=problem_buttons, resize_keyboard=True))
        return
    if message.text not in PRIORITIES:
        await message.answer("Виберіть пріорітет зі списку.")
        return
    user_data[message.from_user.id]['priority'] = message.text
    user_data[message.from_user.id]['step'] = 'waiting_description'
    await message.answer(
        "Тепер ви можете надсилати текст, фото або відео. Коли все готово — натисніть '	Відправити задачу ✅'.",
        reply_markup=get_send_kb()
    )

# Сбор текста и медиа
@dp.message(lambda m: m.from_user.id in user_data and user_data[m.from_user.id]['step'] == 'waiting_description')
async def collect_attachments(message: types.Message):
    data = user_data[message.from_user.id]
    if message.text == "⬅️ Назад":
        data['step'] = 'waiting_priority'
        priority_buttons = [[types.KeyboardButton(text=p)] for p in PRIORITIES] + [back_button]
        await message.answer("Виберіть пріорітет задачи:", reply_markup=types.ReplyKeyboardMarkup(keyboard=priority_buttons, resize_keyboard=True))
        return
    elif message.text == "Відправити задачу ✅":
        await send_task(message)
        return

    if message.text:
        data['text'] += message.text + "\n"
        await message.answer("Текст додан! Продовжуйте або натисніть 'Відправити задачу ✅'.")
    elif message.photo:
        file_id = message.photo[-1].file_id
        data['attachments'].append({'type': 'photo', 'file_id': file_id})
        await message.answer("Фото додано!")
    elif message.video:
        file_id = message.video.file_id
        data['attachments'].append({'type': 'video', 'file_id': file_id})
        await message.answer("Відео додано!")

async def send_task(message: types.Message):
    global task_number
    data = user_data[message.from_user.id]
    task_number += 1
    task_id = str(task_number)
    tasks[task_id] = {
        "office": data['office'],
        "username": data['username'],
        "problem_type": data['problem_type'],
        "priority": data['priority'],
        "text": data['text'],
        "attachments": data['attachments'],
        "status": "new",
        "created_at": datetime.now().strftime('%d.%m.%Y %H:%M')
    }
    task_counters["new"] += 1
    save_tasks()
    save_counter()

    report_msg = (
        f"🚨 НОВА ЗАДАЧА #{task_id}\n"
        f"🏢 Офіс: {data['office']}\n"
        f"👤 Користувач: @{data['username']}\n"
        f"🔧 Тип: {data['problem_type']}\n"
        f"{data['priority']} Пріорітет\n"
        f"🕒 Створена: {tasks[task_id]['created_at']}\n"
        f"📌 Статус: {TASK_STATUSES['new']}\n\n"
    )
    if data['text']:
        report_msg += f"📄 Опис:\n{data['text']}\n"

    media_group = []
    for att in data['attachments']:
        if att['type'] == 'photo':
            media_group.append(InputMediaPhoto(media=att['file_id']))
        elif att['type'] == 'video':
            media_group.append(InputMediaVideo(media=att['file_id']))

    if media_group:
        await bot.send_media_group(SUPPORT_CHAT_ID, media_group)
    await bot.send_message(SUPPORT_CHAT_ID, report_msg, reply_markup=get_task_kb(task_id))

    kb = admin_kb if message.from_user.id in ADMIN_IDS else user_kb
    await message.answer("✅ Звернення відправлено!", reply_markup=kb)
    del user_data[message.from_user.id]

# Callback задачи
@dp.callback_query(lambda c: c.data.startswith(("take_", "complete_", "reject_")))
async def process_task_status(callback: types.CallbackQuery):
    action, task_id = callback.data.split("_", 1)
    if task_id not in tasks:
        await callback.answer("Завдання не знайдено!")
        return
    old_status = tasks[task_id]["status"]
    if action == "take":
        tasks[task_id]["status"] = "in_progress"
        tasks[task_id]["assigned_to"] = callback.from_user.username
    elif action == "complete":
        tasks[task_id]["status"] = "completed"
    elif action == "reject":
        tasks[task_id]["status"] = "rejected"
    task_counters[old_status] -= 1
    task_counters[tasks[task_id]["status"]] += 1
    tasks[task_id]["processed_at"] = datetime.now().strftime('%d.%m.%Y %H:%M')
    save_tasks()

    task = tasks[task_id]
    status_text = TASK_STATUSES[task['status']]
    updated_msg = (
        f"🚨 ЗАДАЧА #{task_id}\n"
        f"🏢 Офіс: {task['office']}\n"
        f"👤 Користувач: @{task['username']}\n"
        f"🔧 Тип: {task['problem_type']}\n"
        f"{task['priority']} Приоритет\n"
        f"🕒 Створена: {task['created_at']}\n"
        f"👷 Виконавець: @{task.get('assigned_to','-')}\n"
        f"⏱ Статус: {status_text}\n"
        f"🕒 Оновлено: {task['processed_at']}\n\n"
        f"📄 Опис:\n{task.get('text','')}"
    )
    await callback.message.edit_text(updated_msg, reply_markup=get_task_kb(task_id))
    await callback.answer(f"Статус змінено на {status_text}")

# Статистика
@dp.callback_query(lambda c: c.data == "show_stats")
async def show_stats_btn(callback: types.CallbackQuery):
    stats_msg = (
        "📊 Статистика задач:\n"
        f"{TASK_STATUSES['new']}: {task_counters['new']}\n"
        f"{TASK_STATUSES['in_progress']}: {task_counters['in_progress']}\n"
        f"{TASK_STATUSES['completed']}: {task_counters['completed']}\n"
        f"{TASK_STATUSES['rejected']}: {task_counters['rejected']}\n\n"
        f"Всего задач: {sum(task_counters.values())}"
    )
    await bot.send_message(SUPPORT_CHAT_ID, stats_msg)
    await callback.answer()

@dp.message(lambda m: m.text == "Статистика 📊")
async def show_stats(message: types.Message):
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("Доступно тільки адмінам")
        return
    stats_msg = (
        "📊 Статистика задач:\n"
        f"{TASK_STATUSES['new']}: {task_counters['new']}\n"
        f"{TASK_STATUSES['in_progress']}: {task_counters['in_progress']}\n"
        f"{TASK_STATUSES['completed']}: {task_counters['completed']}\n"
        f"{TASK_STATUSES['rejected']}: {task_counters['rejected']}\n\n"
        f"Всего задач: {sum(task_counters.values())}"
    )
    await message.answer(stats_msg)

@dp.message()
async def handle_other_messages(message: types.Message):
    kb = admin_kb if message.from_user.id in ADMIN_IDS else user_kb
    await message.answer("Будь ласка, використовуйте кнопки меню", reply_markup=kb)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
