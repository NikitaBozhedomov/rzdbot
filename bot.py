import logging

from telegram.ext import (
    ApplicationBuilder, CallbackQueryHandler, CommandHandler,
    ConversationHandler, MessageHandler, filters,
)

import db
import handlers as h
from config import BOT_TOKEN


def build_conversation() -> ConversationHandler:
    return ConversationHandler(
        entry_points=[CallbackQueryHandler(h.add_trip, pattern="^add_trip$")],
        states={
            h.DATE_INPUT: [CallbackQueryHandler(h.handle_calendar)],
            h.CITY_INPUT: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, h.set_city_text),
                CallbackQueryHandler(h.handle_city_suggestion, pattern="^city_suggest_"),
                CallbackQueryHandler(h.set_city_retry, pattern="^set_city_retry$"),
            ],
            h.SEATS: [
                CallbackQueryHandler(h.search_trains, pattern="^search_trains_(train|suburban)$"),
                CallbackQueryHandler(h.filter_by_time, pattern="^time_"),
                CallbackQueryHandler(h.set_city, pattern="^set_(from|to)$"),
                CallbackQueryHandler(h.ask_date_input, pattern="^set_date$"),
                CallbackQueryHandler(h.back_to_main_keyboard, pattern="^back_to_main$"),
            ],
        },
        fallbacks=[CallbackQueryHandler(h.cancel, pattern="^main_menu$")],
    )


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    db.init_db()

    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", h.start))
    app.add_handler(CommandHandler("help", h.help_command))
    app.add_handler(build_conversation())
    app.add_handler(CallbackQueryHandler(h.cancel, pattern="^main_menu$"))
    app.add_handler(CallbackQueryHandler(h.save_results, pattern="^button_save$"))
    app.add_handler(CallbackQueryHandler(h.check_trips, pattern="^check_trips$"))
    app.run_polling()


if __name__ == "__main__":
    main()