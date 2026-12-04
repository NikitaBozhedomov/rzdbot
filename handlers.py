import logging
from datetime import date as date_cls

import requests
from telegram import Update
from telegram.error import TelegramError
from telegram.ext import ContextTypes, ConversationHandler
from telegram_bot_calendar import DetailedTelegramCalendar

import db
import keyboards as kb
import stations
import yandex
from config import MAX_SEGMENTS_WITHOUT_FILTER

log = logging.getLogger(__name__)

DATE_INPUT, CITY_INPUT, SEATS = range(3)
Ctx = ContextTypes.DEFAULT_TYPE

START_TEXT = (
    "Добрый день! Я бот, который поможет тебе найти билет на поезд 🚂\n"
    "🔄 Обновить: /start\n"
    "❓ Справка: /help\n"
    "<a href='https://t.me/rwb_tickets_bot_channel/5'>⚠️ Сообщить об ошибке</a>\n"
)
HELP_TEXT = (
    "Студенческий проект команды RwB. Просмотр расписания поездов Яндекс.Расписания\n\n"
    "ℹ️<b>СПРАВКА</b>\n\n"
    "Канал: <a href='https://t.me/+6wR89rQLkkQ5ZDEy'>РЖД билеты</a>\n"
    "Чат: <a href='https://t.me/+kodKcis2WYc0MDQy'>RwB Chat</a>\n"
    "В канале вы можете написать отзыв, сообщить об ошибке, а также узнать о последних обновлениях.\n\n"
    "<a href='https://t.me/rwb_tickets_bot_channel/2'>📋 Инструкция по использованию</a>\n\n"
    "/help - <b>Справка</b>\n"
    "/start - <b>Главное меню</b>"
)
STEP_NAMES = {"y": "год", "m": "месяц", "d": "день"}
PROMPTS = {"from_city": "город отправления", "to_city": "город прибытия"}


# ---------- вспомогательное ----------
async def _delete(chat, message_id: int) -> None:
    try:
        await chat.delete_message(message_id)
    except TelegramError:
        pass


async def _cleanup(chat, user_data: dict, keys=("temp_msg_id", "error_msg_id", "msg_id")) -> None:
    for key in keys:
        message_id = user_data.pop(key, None)
        if message_id:
            await _delete(chat, message_id)


async def _show_params(chat, user_data: dict) -> None:
    msg = await chat.send_message("Обновленные параметры:", reply_markup=kb.params_keyboard(user_data))
    user_data["msg_id"] = msg.message_id


def make_calendar() -> DetailedTelegramCalendar:
    return DetailedTelegramCalendar(locale="ru", min_date=date_cls.today())


# ---------- команды ----------
async def help_command(update: Update, context: Ctx):
    await update.message.reply_text(HELP_TEXT, parse_mode="HTML", disable_web_page_preview=True)


async def start(update: Update, context: Ctx):
    kwargs = dict(parse_mode="HTML", disable_web_page_preview=True, reply_markup=kb.start_keyboard())
    if update.message:
        await update.message.reply_text(START_TEXT, **kwargs)
    elif update.callback_query:
        await update.callback_query.answer()
        await update.callback_query.edit_message_text(START_TEXT, **kwargs)


async def cancel(update: Update, context: Ctx):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text(
        "Добрый день! Я бот, который поможет тебе найти билет на поезд 🚂.",
        reply_markup=kb.start_keyboard(),
    )
    context.user_data.clear()
    return ConversationHandler.END


# ---------- параметры поездки ----------
async def add_trip(update: Update, context: Ctx):
    query = update.callback_query
    await query.answer()
    context.user_data.clear()
    msg = await query.edit_message_text("Заполните параметры поездки:", reply_markup=kb.params_keyboard({}))
    context.user_data["msg_id"] = msg.message_id
    return SEATS


async def set_city(update: Update, context: Ctx):
    query = update.callback_query
    await query.answer()
    ud = context.user_data
    await _cleanup(query.message.chat, ud, ("msg_id",))
    ud["city_field"] = "from_city" if query.data == "set_from" else "to_city"
    msg = await query.message.reply_text(f"Введите {PROMPTS[ud['city_field']]}:")
    ud["temp_msg_id"] = msg.message_id
    return CITY_INPUT


async def set_city_text(update: Update, context: Ctx):
    ud = context.user_data
    chat = update.message.chat
    await _cleanup(chat, ud, ("temp_msg_id", "error_msg_id"))

    city = stations.find_city(update.message.text)
    if city:
        ud[ud["city_field"]] = city
        await _cleanup(chat, ud, ("msg_id",))
        try:
            await update.message.delete()
        except TelegramError:
            pass
        await _show_params(chat, ud)
        return SEATS

    suggestions = stations.suggest_cities(update.message.text)
    if suggestions:
        msg = await update.message.reply_text(
            "Возможно, вы имели в виду:", reply_markup=kb.suggestions_keyboard(suggestions)
        )
        ud["temp_msg_id"] = msg.message_id
    else:
        msg = await update.message.reply_text("Город не найден. Попробуйте ещё раз:")
        ud["error_msg_id"] = msg.message_id
    return CITY_INPUT


async def handle_city_suggestion(update: Update, context: Ctx):
    query = update.callback_query
    await query.answer()
    ud = context.user_data
    ud[ud["city_field"]] = query.data.removeprefix("city_suggest_")
    await _cleanup(query.message.chat, ud)
    await _show_params(query.message.chat, ud)
    return SEATS


async def set_city_retry(update: Update, context: Ctx):
    query = update.callback_query
    await query.answer()
    ud = context.user_data
    msg = await query.message.reply_text(f"Введите {PROMPTS[ud['city_field']]}:")
    ud["temp_msg_id"] = msg.message_id
    return CITY_INPUT


async def ask_date_input(update: Update, context: Ctx):
    query = update.callback_query
    await query.answer()
    markup, _ = make_calendar().build()
    await query.message.reply_text("Выберите дату отправления:", reply_markup=markup)
    return DATE_INPUT


async def handle_calendar(update: Update, context: Ctx):
    query = update.callback_query
    await query.answer()
    result, markup, step = make_calendar().process(query.data)

    if not result and markup:
        await query.edit_message_text(f"Выберите {STEP_NAMES[step]}:", reply_markup=markup)
        return DATE_INPUT

    ud = context.user_data
    ud["date"] = str(result)
    await _cleanup(query.message.chat, ud, ("msg_id",))
    msg = await query.edit_message_text("Обновленные параметры:", reply_markup=kb.params_keyboard(ud))
    ud["msg_id"] = msg.message_id
    return SEATS


async def back_to_main_keyboard(update: Update, context: Ctx):
    query = update.callback_query
    await query.answer()
    msg = await query.edit_message_text("Обновленные параметры:", reply_markup=kb.params_keyboard(context.user_data))
    context.user_data["msg_id"] = msg.message_id
    return SEATS


# ---------- поиск ----------
async def _send_results(query, ud: dict, segments: list[dict]) -> None:
    texts = [yandex.format_segment(s) for s in segments]
    for text in texts:
        await query.message.reply_text(yandex.as_html(text), parse_mode="HTML")

    url = yandex.site_url(ud["transport_type"], ud["from_code"], ud["to_code"], ud["date"])
    ud["last_search_results"] = texts
    ud["urlsave"] = url

    await query.message.reply_text(f"Ссылка на билеты: {url}")
    await query.message.reply_text(
        "Сохранить в избранное? (Можно хранить только один день)", reply_markup=kb.save_keyboard()
    )
    await query.message.reply_text(
        "Если вы хотите выбрать другое направление, я к вашим услугам",
        reply_markup=kb.start_keyboard(),
    )


async def search_trains(update: Update, context: Ctx):
    query = update.callback_query
    await query.answer()
    ud = context.user_data

    missing = [
        name for field, name in (
            ("from_city", "Город отправления"),
            ("to_city", "Город прибытия"),
            ("date", "Дату поездки"),
        ) if field not in ud
    ]
    if missing:
        await query.edit_message_text(
            f"📌Пожалуйста, укажите: {', '.join(missing)}.📌",
            reply_markup=kb.params_keyboard(ud),
        )
        return SEATS

    ud["transport_type"] = query.data.removeprefix("search_trains_")
    ud["from_code"] = stations.get_code(ud["from_city"])
    ud["to_code"] = stations.get_code(ud["to_city"])

    try:
        segments = yandex.search_segments(ud["from_code"], ud["to_code"], ud["transport_type"], ud["date"])
    except requests.RequestException:
        log.exception("Yandex API error")
        await query.message.reply_text("Ошибка при поиске рейсов. Проверьте корректность данных.")
        return ConversationHandler.END

    if not segments:
        await query.edit_message_text("Не найдено подходящих рейсов на выбранную дату.")
        return ConversationHandler.END

    if len(segments) > MAX_SEGMENTS_WITHOUT_FILTER:
        ud["all_segments"] = segments
        await query.edit_message_text(
            "Найдено много поездов. Пожалуйста, выберите желаемое время отправления:",
            reply_markup=kb.time_keyboard(),
        )
        return SEATS

    await _send_results(query, ud, segments)
    return ConversationHandler.END


async def filter_by_time(update: Update, context: Ctx):
    query = update.callback_query
    await query.answer()
    ud = context.user_data

    filtered = yandex.filter_by_interval(ud.get("all_segments", []), query.data)
    if not filtered:
        await query.edit_message_text(
            "Поездов в выбранном интервале не найдено. Попробуйте другой интервал.",
            reply_markup=kb.time_keyboard(),
        )
        return SEATS

    await _send_results(query, ud, filtered)
    return ConversationHandler.END


# ---------- сохранённые поездки ----------
async def save_results(update: Update, context: Ctx):
    query = update.callback_query
    await query.answer("Сохранено!")
    ud = context.user_data
    text = (
        "=== Результаты поиска ===\n"
        + "\n\n".join(ud.get("last_search_results", []))
        + "\n\n=== Ссылка на билеты ===\n"
        + ud.get("urlsave", "")
    )
    db.save_trip(query.from_user.id, text)


async def check_trips(update: Update, context: Ctx):
    query = update.callback_query
    await query.answer()
    try:
        trip = db.get_trip(query.from_user.id)
    except Exception:
        log.exception("DB error")
        await query.edit_message_text("⚠️ Ошибка при загрузке данных")
        return
    text = f"Ваши поездки:\n\n{trip}" if trip else "У вас нет сохранённых поездок."
    await query.edit_message_text(text, reply_markup=kb.main_menu_keyboard())