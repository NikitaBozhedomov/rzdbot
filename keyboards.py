from datetime import datetime

from telegram import InlineKeyboardButton as Btn, InlineKeyboardMarkup as Markup

LABELS = {"from_city": "Город отправления", "to_city": "Город прибытия"}
PLACEHOLDERS = {"from_city": "Город отправления ➡️", "to_city": "Город прибытия ⬅️"}


def start_keyboard() -> Markup:
    return Markup([
        [Btn("Добавить поездку ➕", callback_data="add_trip")],
        [Btn("Сохраненные даты 📁", callback_data="check_trips")],
        [Btn("Оставить отзыв ⭐️", url="https://t.me/rwb_tickets_bot_channel/4")],
    ])


def main_menu_keyboard() -> Markup:
    return Markup([[Btn("Главное меню", callback_data="main_menu")]])


def params_keyboard(data: dict) -> Markup:
    def city_label(field: str) -> str:
        city = data.get(field)
        return f"{LABELS[field]}: {city}" if city else PLACEHOLDERS[field]

    date = data.get("date")
    date_label = datetime.strptime(date, "%Y-%m-%d").strftime("%d/%m/%Y") if date else "Дата 🗓️"

    return Markup([
        [Btn(city_label("from_city"), callback_data="set_from")],
        [Btn(city_label("to_city"), callback_data="set_to")],
        [Btn(date_label, callback_data="set_date")],
        [
            Btn("Найти поезда 🚂", callback_data="search_trains_train"),
            Btn("Найти электрички 🚃", callback_data="search_trains_suburban"),
        ],
        [Btn("Главное меню 🏠", callback_data="main_menu")],
    ])


def suggestions_keyboard(names: list[str]) -> Markup:
    rows = [[Btn(n, callback_data=f"city_suggest_{n}")] for n in names]
    rows.append([Btn("Ввести заново", callback_data="set_city_retry")])
    return Markup(rows)


def time_keyboard() -> Markup:
    return Markup([
        [Btn("00:00-06:00", callback_data="time_0_6")],
        [Btn("06:00-12:00", callback_data="time_6_12")],
        [Btn("12:00-18:00", callback_data="time_12_18")],
        [Btn("18:00-00:00", callback_data="time_18_24")],
    ])


def save_keyboard() -> Markup:
    return Markup([[Btn("Сохранить", callback_data="button_save")]])