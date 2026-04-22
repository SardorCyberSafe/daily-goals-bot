#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
📋 Telegram Bot - Ежедневные Цели
Красивый дизайн с напоминаниями и чекбоксами
"""

import logging
import threading
import time
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    MessageHandler, ContextTypes, ConversationHandler, filters
)

# ============== НАСТРОЙКИ ==============
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"
DATA_FILE = Path(__file__).parent / "goals_data.json"
SETTINGS_FILE = Path(__file__).parent / "goals_settings.json"

# Состояния
ADD_GOAL, EDIT_GOAL, SET_REMINDER_TIME, SET_LANGUAGE = range(4)

# ============== ЛОГИРОВАНИЕ ==============
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
    file=Path(__file__).parent / "bot.log"
)
logger = logging.getLogger(__name__)

# ============== КЛАСС ДАННЫХ ==============
class DataStore:
    """Хранилище данных с автоматическим сохранением"""

    def __init__(self):
        self.data = self._load()
        self.settings = self._load_settings()
        self._lock = threading.Lock()

    def _load(self):
        if DATA_FILE.exists():
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        return {}

    def _load_settings(self):
        if SETTINGS_FILE.exists():
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        return {
            "reminder_time": "09:00",
            "reminder_enabled": True,
            "language": "uz",
            "timezone": "Asia/Tashkent"
        }

    def save(self):
        with self._lock:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)

    def save_settings(self):
        with self._lock:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=2)

    def get_user_data(self, user_id: int):
        return self.data.get(str(user_id), {})

    def get_today_goals(self, user_id: int):
        user_data = self.get_user_data(user_id)
        today = datetime.now().strftime("%Y-%m-%d")
        return user_data.get(today, [])

    def add_goal(self, user_id: int, text: str):
        user_id_str = str(user_id)
        today = datetime.now().strftime("%Y-%m-%d")

        if user_id_str not in self.data:
            self.data[user_id_str] = {}
        if today not in self.data[user_id_str]:
            self.data[user_id_str][today] = []

        goal_id = len(self.data[user_id_str][today]) + 1
        self.data[user_id_str][today].append({
            "id": goal_id,
            "text": text,
            "done": False,
            "created_at": datetime.now().isoformat()
        })
        self.save()
        return goal_id

    def toggle_goal(self, user_id: int, goal_id: int):
        user_id_str = str(user_id)
        today = datetime.now().strftime("%Y-%m-%d")

        if user_id_str in self.data and today in self.data[user_id_str]:
            for goal in self.data[user_id_str][today]:
                if goal["id"] == goal_id:
                    goal["done"] = not goal["done"]
                    goal["done_at"] = datetime.now().isoformat() if goal["done"] else None
                    self.save()
                    return True
        return False

    def update_goal(self, user_id: int, goal_id: int, new_text: str):
        user_id_str = str(user_id)
        today = datetime.now().strftime("%Y-%m-%d")

        if user_id_str in self.data and today in self.data[user_id_str]:
            for goal in self.data[user_id_str][today]:
                if goal["id"] == goal_id:
                    goal["text"] = new_text
                    self.save()
                    return True
        return False

    def delete_goal(self, user_id: int, goal_id: int):
        user_id_str = str(user_id)
        today = datetime.now().strftime("%Y-%m-%d")

        if user_id_str in self.data and today in self.data[user_id_str]:
            self.data[user_id_str][today] = [g for g in self.data[user_id_str][today] if g["id"] != goal_id]
            self.save()
            return True
        return False

    def clear_today_goals(self, user_id: int):
        user_id_str = str(user_id)
        today = datetime.now().strftime("%Y-%m-%d")

        if user_id_str in self.data and today in self.data[user_id_str]:
            self.data[user_id_str][today] = []
            self.save()
            return True
        return False

    def get_all_users(self):
        return list(self.data.keys())

# Глобальный хранилище
store = DataStore()

# ============== ЛОКАЛИЗАЦИЯ ==============
MESSAGES = {
    "uz": {
        "welcome": "👋 <b>Assalom, {name}!</b>\n\n📋 Kunlik maqsadlaringizni boshqarish uchun bot.\n✏️ Maqsad qo'shing, bajaring va kuzating.\n\n🎛️ Sozlamalardan vaqtni o'zgartiring.",
        "help": "📖 <b>Buyruqlar:</b>\n\n/start - Boshlash\n/goals - Maqsadlarni ko'rish\n/add - Maqsad qo'shish\n/settings - Sozlamalar\n\n💡 Bosish orqali maqsadni bajaring!",
        "main_menu": "📋 <b>Asosiy menyu</b>\n\nQuyidagilardan birini tanlang:",
        "goals_title": "📋 <b>Sana: {date}</b>\n━━━",
        "no_goals": "📝 Bugun uchun maqsad yo'q.\n➕ 'Maqsad q\'oshish' tugmasini bosing!",
        "progress": "\n━━━\n📊 Progress: {done}/{total} ({percent}%)",
        "progress_done": "\n🎉 Barcha maqsadlar bajarildi!",
        "progress_good": "\n💪 Yaxshi natija!",
        "goal_added": "✅ <b>Maqsad qo'shildi!</b>\n\n📝 #{id} {text}",
        "enter_goal": "✏️ Yangi maqsadni kiriting:",
        "goal_toggled": "✅ Maqsad yangilandi!",
        "goal_deleted": "🗑️ Maqsad o'chirildi!",
        "select_goal": "👆 Maqsadni tanlang:",
        "enter_new_text": "✏️ Yangi matnni kiriting:",
        "goal_updated": "✏️ Maqsad yangilandi!",
        "confirm_clear": "⚠️ <b>Ishonchingiz komilmi?</b>\n🗑️ Barcha maqsadlar o'chiriladi!",
        "cleared": "🧹 Barcha maqsadlar tozalandi!",
        "settings_title": "🎛️ <b>Soslamalar</b>\n\nO'zingiz的需求 sozlang:",
        "reminder_time": "⏰ <b>Eslatma vaqti:</b> {time}",
        "reminder_enabled": "🔔 Eslatma: {status}",
        "language": "🌐 Til: {lang}",
        "set_reminder": "⏰ Eslatma vaqtini soat formatida kiriting (masalan: 09:00):",
        "invalid_time": "❌ Noto'g'ri vaqt formati! Qayta urining:",
        "reminder_set": "✅ Eslatma vaqti o'rnatildi: {time}",
        "select_language": "🌐 Tilni tanlang:",
        "language_set": "✅ Til o'zgartirildi: {lang}",
        "cancel": "❌ Bekor qilindi.",
        "back": "🔙 Orqaga",
        "add": "➕ Qo'shish",
        "show": "📋 Ko'rish",
        "complete": "✅ Bajarish",
        "edit": "✏️ O'zgartirish",
        "delete": "🗑️ O'chirish",
        "clear": "🧹 Tozalash",
        "settings": "🎛️ Sozlamalar",
        "reminders": "🔔 Eslatmalar",
        "checkbox_done": "☑️",
        "checkbox_empty": "☐",
    },
    "ru": {
        "welcome": "👋 <b>Привет, {name}!</b>\n\n📋 Бот для управления ежедневными целями.\n✏️ Добавляйте, выполняйте и отслеживайте.\n\n🎛️ Измените время напоминаний в настройках.",
        "help": "📖 <b>Команды:</b>\n\n/start - Начать\n/goals - Показать цели\n/add - Добавить цель\n/settings - Настройки\n\n💡 Нажмите на цель чтобы отметить выполненной!",
        "main_menu": "📋 <b>Главное меню</b>\n\nВыберите действие:",
        "goals_title": "📋 <b>Дата: {date}</b>\n━━━",
        "no_goals": "📝 Нет целей на сегодня.\n➕ Нажмите 'Добавить цель'!",
        "progress": "\n━━━\n📊 Прогресс: {done}/{total} ({percent}%)",
        "progress_done": "\n🎉 Все цели выполнены!",
        "progress_good": "\n💪 Хороший темп!",
        "goal_added": "✅ <b>Цель добавлена!</b>\n\n📝 #{id} {text}",
        "enter_goal": "✏️ Введите новую цель:",
        "goal_toggled": "✅ Цель обновлена!",
        "goal_deleted": "🗑️ Цель удалена!",
        "select_goal": "👆 Выберите цель:",
        "enter_new_text": "✏️ Введите новый текст:",
        "goal_updated": "✏️ Цель изменена!",
        "confirm_clear": "⚠️ <b>Вы уверены?</b>\n🗑️ Все цели будут удалены!",
        "cleared": "🧹 Все цели очищены!",
        "settings_title": "🎛️ <b>Настройки</b>\n\nНастройте бота:",
        "reminder_time": "⏰ <b>Время напоминания:</b> {time}",
        "reminder_enabled": "🔔 Напоминание: {status}",
        "language": "🌐 Язык: {lang}",
        "set_reminder": "⏰ Введите время в формате ЧЧ:ММ (например: 09:00):",
        "invalid_time": "❌ Неверный формат времени! Попробуйте снова:",
        "reminder_set": "✅ Время напоминания установлено: {time}",
        "select_language": "🌐 Выберите язык:",
        "language_set": "✅ Язык изменен: {lang}",
        "cancel": "❌ Отменено.",
        "back": "🔙 Назад",
        "add": "➕ Добавить",
        "show": "📋 Показать",
        "complete": "✅ Выполнить",
        "edit": "✏️ Изменить",
        "delete": "🗑️ Удалить",
        "clear": "🧹 Очистить",
        "settings": "🎛️ Настройки",
        "reminders": "🔔 Напоминания",
        "checkbox_done": "☑️",
        "checkbox_empty": "☐",
    }
}

def t(user_id: int, key: str, **kwargs) -> str:
    """Получить переведенное сообщение"""
    lang = store.settings.get("language", "uz")
    msg = MESSAGES.get(lang, MESSAGES["uz"]).get(key, MESSAGES["ru"].get(key, key))
    return msg.format(**kwargs)

# ============== КЛАВИАТУРЫ ==============
def main_menu_kb(user_id: int):
    """Главное меню"""
    lang = store.settings.get("language", "uz")
    keyboard = [
        [InlineKeyboardButton("📋 Maqsadlarni ko'rish" if lang == "uz" else "📋 Показать цели", callback_data="show_goals")],
        [InlineKeyboardButton("➕ Maqsad qo'shish" if lang == "uz" else "➕ Добавить цель", callback_data="add_goal")],
        [InlineKeyboardButton("✅ Bajarish/Bekor qilish" if lang == "uz" else "✅ Выполнить/Снять", callback_data="complete_goal")],
        [InlineKeyboardButton("✏️ O'zgartirish" if lang == "uz" else "✏️ Изменить", callback_data="edit_goal")],
        [InlineKeyboardButton("🗑️ O'chirish" if lang == "uz" else "🗑️ Удалить", callback_data="delete_goal")],
        [InlineKeyboardButton("🧹 Tozalash" if lang == "uz" else "🧹 Очистить", callback_data="clear_all")],
        [InlineKeyboardButton("🎛️ Sozlamalar" if lang == "uz" else "🎛️ Настройки", callback_data="settings")],
    ]
    return InlineKeyboardMarkup(keyboard)

def goals_kb(user_id: int, goals: list):
    """Клавиатура целей с чекбоксами"""
    keyboard = []
    for goal in goals:
        checkbox = "☑️" if goal["done"] else "☐"
        display_text = f"{checkbox} {goal['text'][:35]}"
        keyboard.append([
            InlineKeyboardButton(display_text, callback_data=f"toggle_{goal['id']}")
        ])
    keyboard.append([
        InlineKeyboardButton("🔙 Orqaga" if store.settings.get("language") == "uz" else "🔙 Назад", callback_data="back_menu")
    ])
    return InlineKeyboardMarkup(keyboard)

def settings_kb():
    """Клавиатура настроек"""
    lang = store.settings.get("language", "uz")
    enabled = store.settings.get("reminder_enabled", True)
    keyboard = [
        [InlineKeyboardButton(
            f"🔔 {'Eslatma yoqilgan' if enabled else 'Eslatma o\'chik'}" if lang == "uz"
            else f"🔔 {'Напоминания включены' if enabled else 'Напоминания выключены'}",
            callback_data="toggle_reminder"
        )],
        [InlineKeyboardButton(
            f"⏰ Vaqt: {store.settings.get('reminder_time', '09:00')}" if lang == "uz"
            else f"⏰ Время: {store.settings.get('reminder_time', '09:00')}",
            callback_data="set_reminder_time"
        )],
        [InlineKeyboardButton(
            f"🌐 Til: {'O'zbekcha' if lang == 'uz' else 'Русский'}" if lang == "uz"
            else f"🌐 Язык: {'O\'zbekcha' if lang == 'uz' else 'Русский'}",
            callback_data="set_language"
        )],
        [InlineKeyboardButton("🔙 Orqaga" if lang == "uz" else "🔙 Назад", callback_data="back_menu")],
    ]
    return InlineKeyboardMarkup(keyboard)

def confirm_kb():
    """Подтверждение"""
    keyboard = [
        [
            InlineKeyboardButton("✅ Ha" if store.settings.get("language") == "uz" else "✅ Да", callback_data="confirm_yes"),
            InlineKeyboardButton("❌ Yo'q" if store.settings.get("language") == "uz" else "❌ Нет", callback_data="back_menu"),
        ]
    ]
    return InlineKeyboardMarkup(keyboard)

def language_kb():
    """Выбор языка"""
    keyboard = [
        [InlineKeyboardButton("🇺🇿 O'zbekcha", callback_data="lang_uz")],
        [InlineKeyboardButton("🇷🇺 Русский", callback_data="lang_ru")],
    ]
    return InlineKeyboardMarkup(keyboard)

def back_kb():
    """Кнопка назад"""
    keyboard = [[InlineKeyboardButton("🔙 Orqaga" if store.settings.get("language") == "uz" else "🔙 Назад", callback_data="back_menu")]]
    return InlineKeyboardMarkup(keyboard)

# ============== ФОРМАТИРОВАНИЕ ==============
def format_goals(user_id: int) -> str:
    """Форматирование целей"""
    goals = store.get_today_goals(user_id)
    today = datetime.now()
    date_str = today.strftime("%d.%m.%Y")

    lang = store.settings.get("language", "uz")
    header = (f"📋 <b>Sana: {date_str}</b>\n━━━" if lang == "uz" else f"📋 <b>Дата: {date_str}</b>\n━━━")

    if not goals:
        return header + "\n" + ("📝 Bugun uchun maqsad yo'q.\n➕ 'Maqsad q\'oshish' tugmasini bosing!"
                                if lang == "uz" else "\n📝 Нет целей на сегодня.\n➕ Нажмите 'Добавить цель'!")

    lines = []
    for goal in goals:
        checkbox = "☑️" if goal["done"] else "☐"
        text = goal["text"]
        if goal["done"]:
            text = f"<s>{text}</s>"
        lines.append(f"{checkbox} <b>{goal['id']}.</b> {text}")

    total = len(goals)
    done = sum(1 for g in goals if g["done"])
    percent = int((done / total) * 100) if total > 0 else 0

    progress = f"\n📊 Progress: {done}/{total} ({percent}%)"
    if done == total and total > 0:
        progress += "\n🎉 Barcha maqsadlar bajarildi!" if lang == "uz" else "\n🎉 Все цели выполнены!"
    elif done >= total // 2:
        progress += "\n💪 Yaxshi natija!" if lang == "uz" else "\n💪 Хороший темп!"

    return header + "\n" + "\n".join(lines) + "\n━━━" + progress

# ============== НАПОМИНАНИЯ ==============
class ReminderScheduler:
    """Планировщик напоминаний"""

    def __init__(self, app: Application):
        self.app = app
        self.running = True
        self._thread: Optional[threading.Thread] = None

    def start(self):
        """Запуск планировщика"""
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        logger.info("Reminder scheduler started")

    def _run(self):
        """Основной цикл напоминаний"""
        while self.running:
            try:
                now = datetime.now()
                reminder_time = store.settings.get("reminder_time", "09:00")

                try:
                    target_hour, target_minute = map(int, reminder_time.split(":"))
                except:
                    target_hour, target_minute = 9, 0

                # Проверяем каждую минуту
                if now.hour == target_hour and now.minute == target_minute:
                    if store.settings.get("reminder_enabled", True):
                        self._send_reminders()

                # Также проверяем каждый час для целей без времени
                if now.minute == 0:
                    self._check_incomplete_goals()

            except Exception as e:
                logger.error(f"Reminder error: {e}")

            time.sleep(60)  # Проверяем каждую минуту

    def _send_reminders(self):
        """Отправка напоминаний всем пользователям"""
        lang = store.settings.get("language", "uz")

        for user_id_str in store.get_all_users():
            try:
                user_id = int(user_id_str)
                goals = store.get_today_goals(user_id)

                if goals:
                    undone = [g for g in goals if not g["done"]]
                    if undone:
                        msg = ("📌 <b>Kunlik eslatma!</b>\n\n"
                               f"🎯 {len(undone)} ta maqsad bajarilishi kerak!\n\n"
                               if lang == "uz" else
                               "📌 <b>Ежедневное напоминание!</b>\n\n"
                               f"🎯 {len(undone)} целей ожидают выполнения!\n\n")

                        for g in undone[:5]:
                            msg += f"☐ {g['text'][:50]}\n"

                        if len(undone) > 5:
                            msg += f"\n...va yana {len(undone) - 5} ta" if lang == "uz" else f"\n...и ещё {len(undone) - 5}"

                        keyboard = [[
                            InlineKeyboardButton(
                                "📋 Maqsadlarni ko'rish" if lang == "uz" else "📋 Посмотреть цели",
                                callback_data="show_goals"
                            )
                        ]]

                        self.app.bot.send_message(
                            chat_id=user_id,
                            text=msg,
                            parse_mode="HTML",
                            reply_markup=InlineKeyboardMarkup(keyboard)
                        )

                        logger.info(f"Reminder sent to user {user_id}")

            except Exception as e:
                logger.error(f"Failed to send reminder to {user_id_str}: {e}")

    def _check_incomplete_goals(self):
        """Проверка невыполненных целей к вечеру"""
        now = datetime.now()
        if now.hour == 20:  # 20:00 напоминание
            self._send_reminders()

    def stop(self):
        """Остановка планировщика"""
        self.running = False

# Глобальный планировщик
reminder_scheduler: Optional[ReminderScheduler] = None

# ============== ОБРАБОТЧИКИ ==============
async def start_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /start"""
    name = update.effective_user.first_name
    await update.message.reply_text(
        t(update.effective_user.id, "welcome", name=name),
        parse_mode="HTML",
        reply_markup=main_menu_kb(update.effective_user.id)
    )

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /help"""
    await update.message.reply_text(
        t(update.effective_user.id, "help"),
        parse_mode="HTML"
    )

async def goals_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /goals"""
    text = format_goals(update.effective_user.id)
    await update.message.reply_text(
        text,
        parse_mode="HTML",
        reply_markup=goals_kb(update.effective_user.id, store.get_today_goals(update.effective_user.id))
    )

async def add_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /add"""
    await update.message.reply_text(
        t(update.effective_user.id, "enter_goal"),
        parse_mode="HTML",
        reply_markup=back_kb()
    )
    return ADD_GOAL

async def settings_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Команда /settings"""
    lang = store.settings.get("language", "uz")
    reminder_enabled = store.settings.get("reminder_enabled", True)

    text = (f"🎛️ <b>Soslamalar</b>\n\n"
            f"⏰ Eslatma vaqti: {store.settings.get('reminder_time', '09:00')}\n"
            f"🔔 Eslatma: {'Yoqilgan' if reminder_enabled else 'O\'chik'}\n"
            f"🌐 Til: {'O\'zbekcha' if lang == 'uz' else 'Русский'}"
            if lang == "uz" else
            f"🎛️ <b>Настройки</b>\n\n"
            f"⏰ Время напоминания: {store.settings.get('reminder_time', '09:00')}\n"
            f"🔔 Напоминания: {'Включены' if reminder_enabled else 'Выключены'}\n"
            f"🌐 Язык: {'O\'zbekcha' if lang == 'uz' else 'Русский'}")

    await update.message.reply_text(text, parse_mode="HTML", reply_markup=settings_kb())

async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка callback запросов"""
    query = update.callback_query
    await query.answer()
    user_id = query.from_user.id
    data = query.data
    lang = store.settings.get("language", "uz")

    # Показать цели
    if data == "show_goals":
        goals = store.get_today_goals(user_id)
        text = format_goals(user_id)
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=goals_kb(user_id, goals))

    # Добавить цель
    elif data == "add_goal":
        await query.message.reply_text(
            t(user_id, "enter_goal"),
            parse_mode="HTML",
            reply_markup=back_kb()
        )
        context.user_data["awaiting"] = "add"
        return ADD_GOAL

    # Переключить выполнение
    elif data.startswith("toggle_"):
        goal_id = int(data.split("_")[1])
        store.toggle_goal(user_id, goal_id)
        goals = store.get_today_goals(user_id)
        text = format_goals(user_id)
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=goals_kb(user_id, goals))

    # Изменить цель
    elif data == "edit_goal":
        goals = store.get_today_goals(user_id)
        if not goals:
            await query.answer("📝 Maqsad yo'q!" if lang == "uz" else "📝 Нет целей!", show_alert=True)
            return

        keyboard = []
        for goal in goals:
            keyboard.append([
                InlineKeyboardButton(f"✏️ {goal['text'][:30]}", callback_data=f"edit_start_{goal['id']}")
            ])
        keyboard.append([InlineKeyboardButton("🔙 Orqaga" if lang == "uz" else "🔙 Назад", callback_data="back_menu")])

        await query.edit_message_text(
            t(user_id, "select_goal"),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data.startswith("edit_start_"):
        goal_id = int(data.split("_")[-1])
        context.user_data["edit_goal_id"] = goal_id
        await query.message.reply_text(
            t(user_id, "enter_new_text"),
            parse_mode="HTML",
            reply_markup=back_kb()
        )
        return EDIT_GOAL

    # Удалить цель
    elif data == "delete_goal":
        goals = store.get_today_goals(user_id)
        if not goals:
            await query.answer("📝 Maqsad yo'q!" if lang == "uz" else "📝 Нет целей!", show_alert=True)
            return

        keyboard = []
        for goal in goals:
            keyboard.append([
                InlineKeyboardButton(f"🗑️ {goal['text'][:30]}", callback_data=f"delete_confirm_{goal['id']}")
            ])
        keyboard.append([InlineKeyboardButton("🔙 Orqaga" if lang == "uz" else "🔙 Назад", callback_data="back_menu")])

        await query.edit_message_text(
            t(user_id, "select_goal"),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    elif data.startswith("delete_confirm_"):
        goal_id = int(data.split("_")[-1])
        store.delete_goal(user_id, goal_id)
        await query.answer(t(user_id, "goal_deleted"))
        goals = store.get_today_goals(user_id)
        text = format_goals(user_id)
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=goals_kb(user_id, goals))

    # Выполнить/Снять
    elif data == "complete_goal":
        goals = store.get_today_goals(user_id)
        if not goals:
            await query.answer("📝 Maqsad yo'q!" if lang == "uz" else "📝 Нет целей!", show_alert=True)
            return

        keyboard = []
        for goal in goals:
            checkbox = "☑️" if goal["done"] else "☐"
            keyboard.append([
                InlineKeyboardButton(f"{checkbox} {goal['text'][:30]}", callback_data=f"toggle_{goal['id']}")
            ])
        keyboard.append([InlineKeyboardButton("🔙 Orqaga" if lang == "uz" else "🔙 Назад", callback_data="back_menu")])

        await query.edit_message_text(
            t(user_id, "select_goal"),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    # Очистить все
    elif data == "clear_all":
        goals = store.get_today_goals(user_id)
        if not goals:
            await query.answer("📝 Maqsad yo'q!" if lang == "uz" else "📝 Нет целей!", show_alert=True)
            return

        await query.edit_message_text(
            t(user_id, "confirm_clear"),
            parse_mode="HTML",
            reply_markup=confirm_kb()
        )

    elif data == "confirm_yes":
        store.clear_today_goals(user_id)
        await query.answer(t(user_id, "cleared"))
        goals = store.get_today_goals(user_id)
        text = format_goals(user_id)
        await query.edit_message_text(text, parse_mode="HTML", reply_markup=goals_kb(user_id, goals))

    # Настройки
    elif data == "settings":
        lang = store.settings.get("language", "uz")
        reminder_enabled = store.settings.get("reminder_enabled", True)

        text = (f"🎛️ <b>Soslamalar</b>\n\n"
                f"⏰ Eslatma vaqti: {store.settings.get('reminder_time', '09:00')}\n"
                f"🔔 Eslatma: {'Yoqilgan' if reminder_enabled else 'O\'chik'}\n"
                f"🌐 Til: {'O\'zbekcha' if lang == 'uz' else 'Русский'}"
                if lang == "uz" else
                f"🎛️ <b>Настройки</b>\n\n"
                f"⏰ Время напоминания: {store.settings.get('reminder_time', '09:00')}\n"
                f"🔔 Напоминания: {'Включены' if reminder_enabled else 'Выключены'}\n"
                f"🌐 Язык: {'O\'zbekcha' if lang == 'uz' else 'Русский'}")

        await query.edit_message_text(text, parse_mode="HTML", reply_markup=settings_kb())

    elif data == "toggle_reminder":
        store.settings["reminder_enabled"] = not store.settings.get("reminder_enabled", True)
        store.save_settings()
        await settings_cmd(update, context)

    elif data == "set_reminder_time":
        await query.message.reply_text(
            t(user_id, "set_reminder"),
            parse_mode="HTML",
            reply_markup=back_kb()
        )
        context.user_data["awaiting"] = "reminder_time"
        return SET_REMINDER_TIME

    elif data == "set_language":
        await query.edit_message_text(
            t(user_id, "select_language"),
            parse_mode="HTML",
            reply_markup=language_kb()
        )

    elif data.startswith("lang_"):
        new_lang = data.split("_")[1]
        store.settings["language"] = new_lang
        store.save_settings()
        await query.answer(t(user_id, "language_set", lang=new_lang))
        await settings_cmd(update, context)

    # Назад в меню
    elif data == "back_menu":
        await query.message.delete()
        await context.bot.send_message(
            chat_id=user_id,
            text=t(user_id, "main_menu"),
            parse_mode="HTML",
            reply_markup=main_menu_kb(user_id)
        )

# ============== ОБРАБОТЧИКИ СООБЩЕНИЙ ==============
async def handle_add_goal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка добавления цели"""
    user_id = update.effective_user.id
    text = update.message.text.strip()

    if not text:
        await update.message.reply_text("❌ Matn bo'sh bo'lishi mumkin emas!" if store.settings.get("language") == "uz" else "❌ Текст не может быть пустым!")
        return ADD_GOAL

    goal_id = store.add_goal(user_id, text)
    await update.message.reply_text(
        t(user_id, "goal_added", id=goal_id, text=text),
        parse_mode="HTML"
    )

    goals = store.get_today_goals(user_id)
    await update.message.reply_text(
        format_goals(user_id),
        parse_mode="HTML",
        reply_markup=goals_kb(user_id, goals)
    )

    return ConversationHandler.END

async def handle_edit_goal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка редактирования цели"""
    user_id = update.effective_user.id
    text = update.message.text.strip()

    if not text:
        await update.message.reply_text("❌ Matn bo'sh bo'lishi mumkin emas!" if store.settings.get("language") == "uz" else "❌ Текст не может быть пустым!")
        return EDIT_GOAL

    goal_id = context.user_data.get("edit_goal_id")
    if goal_id:
        store.update_goal(user_id, goal_id, text)
        await update.message.reply_text(t(user_id, "goal_updated"), parse_mode="HTML")

    context.user_data["edit_goal_id"] = None

    goals = store.get_today_goals(user_id)
    await update.message.reply_text(
        format_goals(user_id),
        parse_mode="HTML",
        reply_markup=goals_kb(user_id, goals)
    )

    return ConversationHandler.END

async def handle_reminder_time(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработка установки времени напоминания"""
    user_id = update.effective_user.id
    text = update.message.text.strip()

    try:
        parts = text.split(":")
        if len(parts) != 2:
            raise ValueError()
        hour, minute = int(parts[0]), int(parts[1])
        if not (0 <= hour <= 23 and 0 <= minute <= 59):
            raise ValueError()

        store.settings["reminder_time"] = f"{hour:02d}:{minute:02d}"
        store.save_settings()

        await update.message.reply_text(
            t(user_id, "reminder_set", time=f"{hour:02d}:{minute:02d}"),
            parse_mode="HTML"
        )
        await settings_cmd(update, context)
        return ConversationHandler.END

    except ValueError:
        await update.message.reply_text(t(user_id, "invalid_time"), parse_mode="HTML")
        return SET_REMINDER_TIME

async def handle_cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отмена"""
    context.user_data.clear()
    await update.message.reply_text(
        t(update.effective_user.id, "cancel"),
        reply_markup=main_menu_kb(update.effective_user.id)
    )
    return ConversationHandler.END

# ============== АВТОЗАПУСК WINDOWS ==============
STARTUP_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"

def add_to_startup():
    """Добавить в автозагрузку Windows"""
    try:
        import winreg
        key_path = STARTUP_KEY
        script_path = str(Path(__file__).resolve())

        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
        winreg.SetValueEx(key, "DailyGoalsBot", 0, winreg.REG_SZ, f'pythonw.exe "{script_path}"')
        winreg.CloseKey(key)
        logger.info("Added to Windows startup")
        return True
    except Exception as e:
        logger.error(f"Failed to add to startup: {e}")
        return False

def remove_from_startup():
    """Убрать из автозагрузки Windows"""
    try:
        import winreg
        key_path = STARTUP_KEY

        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
        winreg.DeleteValue(key, "DailyGoalsBot")
        winreg.CloseKey(key)
        logger.info("Removed from Windows startup")
        return True
    except Exception as e:
        logger.error(f"Failed to remove from startup: {e}")
        return False

def is_in_startup():
    """Проверить автозагрузку"""
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, STARTUP_KEY, 0, winreg.KEY_READ)
        winreg.QueryValueEx(key, "DailyGoalsBot")
        winreg.CloseKey(key)
        return True
    except:
        return False

# ============== ГЛАВНАЯ ФУНКЦИЯ ==============
def main():
    """Запуск бота"""
    global reminder_scheduler

    print("=" * 50)
    print("  📋 Kunlik Maqsadlar Bot")
    print("  Daily Goals Telegram Bot")
    print("=" * 50)

    # Проверка токена
    if BOT_TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("\n⚠️  TOKEN SOZLAMASI KERAK!")
        print("1. Telegramda @BotFather ni oching")
        print("2. /newbot buyrug'ini yuboring")
        print("3. Tokenni goals_bot.py fayliga qo'ying")
        print("4. BOT_TOKEN = \"YOUR_BOT_TOKEN_HERE\" ni almashtiring")
        print("\n📝 Misol:")
        print('BOT_TOKEN = "123456789:ABCDefGHIjklMNOPQRSTuvwXYZ"')
        print("\n" + "=" * 50)
        return

    # Автозагрузка
    if not is_in_startup():
        add_to_startup()
        print("✅ Автозагрузка o'rnatildi!")

    # Бесконечный цикл с перезапуском
    while True:
        try:
            print("\n🚀 Bot ishga tushdi!")
            print("📋 /start buyrug'i bilan boshlang")
            print("⏹️  To'xtatish uchun Ctrl+C bosing")
            print("=" * 50)

            # Создание приложения
            application = Application.builder().token(BOT_TOKEN).build()

            # Conversation handlers
            conv_add = ConversationHandler(
                entry_points=[
                    CallbackQueryHandler(callback_handler, pattern="^add_goal$"),
                    CommandHandler("add", add_cmd),
                ],
                states={
                    ADD_GOAL: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_add_goal)],
                },
                fallbacks=[CommandHandler("cancel", handle_cancel)],
            )

            conv_edit = ConversationHandler(
                entry_points=[CallbackQueryHandler(callback_handler, pattern="^edit_start_")],
                states={
                    EDIT_GOAL: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_edit_goal)],
                },
                fallbacks=[CommandHandler("cancel", handle_cancel)],
            )

            conv_reminder = ConversationHandler(
                entry_points=[CallbackQueryHandler(callback_handler, pattern="^set_reminder_time$")],
                states={
                    SET_REMINDER_TIME: [MessageHandler(filters.TEXT & ~filters.COMMAND, handle_reminder_time)],
                },
                fallbacks=[CommandHandler("cancel", handle_cancel)],
            )

            # Регистрация обработчиков
            application.add_handler(CommandHandler("start", start_cmd))
            application.add_handler(CommandHandler("help", help_cmd))
            application.add_handler(CommandHandler("goals", goals_cmd))
            application.add_handler(CommandHandler("settings", settings_cmd))
            application.add_handler(CommandHandler("add", add_cmd))
            application.add_handler(conv_add)
            application.add_handler(conv_edit)
            application.add_handler(conv_reminder)
            application.add_handler(CallbackQueryHandler(callback_handler))

            # Запуск напоминаний
            reminder_scheduler = ReminderScheduler(application)
            reminder_scheduler.start()

            # Бесконечный цикл polling
            application.run_polling(allowed_updates=Update.ALL_TYPES)

        except Exception as e:
            logger.error(f"Xatolik: {e}")
            print(f"\n❌ Xatolik yuz berdi: {e}")
            print("🔄 5 soniyadan so'ng qayta ishga tushish...")
            time.sleep(5)

if __name__ == "__main__":
    main()
