import os
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes, ConversationHandler
from dotenv import load_dotenv
import database

load_dotenv()

# Hardcoded bot token
TELEGRAM_TOKEN = '8311702410:AAEJmGjRd0tQKhjTiAfJvz0GfVYECXsPkeM'

# Admin user IDs (add your Telegram user IDs here)
ADMIN_IDS = [711206300,1487428112
]

SELECTING_DAY_ADD, ENTERING_MENU = 1, 2
SELECTING_DAY_DELETE, ENTERING_DELETE_NUMBERS = 3, 4
ENTERING_NOTICE, SELECTING_NOTICE_DELETE = 5, 6

BANGLA_DAYS = {
    0: 'শনিবার',
    1: 'রবিবার',
    2: 'সোমবার',
    3: 'মঙ্গলবার',
    4: 'বুধবার',
    5: 'বৃহস্পতিবার',
    6: 'শুক্রবার'
}

def is_admin(user_id: int) -> bool:
    """Check if user is admin"""
    if not ADMIN_IDS:
        return False  # No admins set, show user ID for setup
    return user_id in ADMIN_IDS

def get_day_keyboard():
    keyboard = [
        [
            InlineKeyboardButton("শনিবার", callback_data="day_0"),
            InlineKeyboardButton("রবিবার", callback_data="day_1"),
        ],
        [
            InlineKeyboardButton("সোমবার", callback_data="day_2"),
            InlineKeyboardButton("মঙ্গলবার", callback_data="day_3"),
        ],
        [
            InlineKeyboardButton("বুধবার", callback_data="day_4"),
            InlineKeyboardButton("বৃহস্পতিবার", callback_data="day_5"),
        ],
        [
            InlineKeyboardButton("শুক্রবার", callback_data="day_6"),
        ],
    ]
    return InlineKeyboardMarkup(keyboard)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    user_name = update.effective_user.first_name
    
    if not is_admin(user_id):
        await update.message.reply_text(
            f"দুঃখিত {user_name},\n\n"
            f"আপনার User ID: `{user_id}`\n\n"
            "অ্যাক্সেসের জন্য এই ID বট মালিক কে  পাঠান।",
            parse_mode='Markdown'
        )
        return
    
    await update.message.reply_text(
        f"আসসালামু আলাইকুম {user_name}! 🍽️\n\n"
        "আমি আপনার মেনু ম্যানেজার বট।\n\n"
        "কমান্ড মেনু দেখতে / চাপুন অথবা নিচের কমান্ড ব্যবহার করুন:\n\n"
        "/menu - নতুন মেনু যোগ করুন\n"
        "/delete - মেনু মুছে ফেলুন\n"
        "/list - সপ্তাহের সব মেনু দেখুন\n"
        "/notice - নোটিশ ম্যানেজমেন্ট\n"
        "/cancel - বর্তমান অপারেশন বাতিল করুন"
    )

async def add_menu_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("আপনার এই কমান্ড ব্যবহারের অনুমতি নেই।")
        return ConversationHandler.END
    
    await update.message.reply_text(
        "কোন দিনের জন্য মেনু যোগ করতে চান? দিন নির্বাচন করুন:",
        reply_markup=get_day_keyboard()
    )
    return SELECTING_DAY_ADD

async def day_selected_for_add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    day_number = int(query.data.split('_')[1])
    context.user_data['selected_day'] = day_number
    context.user_data['selected_day_name'] = BANGLA_DAYS[day_number]
    
    await query.edit_message_text(
        f"{BANGLA_DAYS[day_number]} নির্বাচিত হয়েছে।\n\n"
        "এখন মেনু আইটেমগুলি পাঠান। প্রতিটি আইটেম আলাদা লাইনে লিখুন:\n\n"
        "উদাহরণ:\n"
        "ভাত\n"
        "ডাল\n"
        "মাছ ভাজা\n"
        "সবজি\n\n"
        "একবারে সব আইটেম পাঠান।"
    )
    return ENTERING_MENU

async def menu_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    menu_text = update.message.text.strip()
    menu_items = [item.strip() for item in menu_text.split('\n') if item.strip()]
    
    if not menu_items:
        await update.message.reply_text("কোনো মেনু আইটেম পাওয়া যায়নি। আবার চেষ্টা করুন।")
        return ENTERING_MENU
    
    day_number = context.user_data['selected_day']
    day_name = context.user_data['selected_day_name']
    
    database.add_menu_items(day_number, day_name, menu_items)
    
    menu_list = '\n'.join([f"{i}. {item}" for i, item in enumerate(menu_items, 1)])
    
    await update.message.reply_text(
        f"{day_name} এর মেনু সফলভাবে যোগ করা হয়েছে!\n\n"
        f"মেনু:\n{menu_list}"
    )
    
    context.user_data.clear()
    return ConversationHandler.END

async def del_menu_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("আপনার এই কমান্ড ব্যবহারের অনুমতি নেই।")
        return ConversationHandler.END
    
    await update.message.reply_text(
        "কোন দিনের মেনু থেকে আইটেম মুছতে চান? দিন নির্বাচন করুন:",
        reply_markup=get_day_keyboard()
    )
    return SELECTING_DAY_DELETE

async def day_selected_for_delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    day_number = int(query.data.split('_')[1])
    context.user_data['selected_day'] = day_number
    
    menu_items = database.get_menu_by_day(day_number)
    
    if not menu_items:
        await query.edit_message_text(
            f"{BANGLA_DAYS[day_number]} এর জন্য কোনো মেনু নেই।"
        )
        context.user_data.clear()
        return ConversationHandler.END
    
    menu_list = '\n'.join([f"{i}. {item}" for i, item in enumerate(menu_items, 1)])
    
    # Add "Clear All" button
    clear_all_keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🗑️ পুরো দিনের মেনু মুছে ফেলুন", callback_data=f"clear_all_{day_number}")]
    ])
    
    await query.edit_message_text(
        f"📋 {BANGLA_DAYS[day_number]} এর বর্তমান মেনু:\n\n{menu_list}\n\n"
        "কোন আইটেমগুলি মুছতে চান? নম্বরগুলি স্পেস দিয়ে আলাদা করে পাঠান।\n"
        "উদাহরণ: 1 3 4\n\n"
        "অথবা নিচের বাটন চাপুন:",
        reply_markup=clear_all_keyboard
    )
    return ENTERING_DELETE_NUMBERS

async def clear_all_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle clearing entire day's menu"""
    query = update.callback_query
    await query.answer()
    
    day_number = int(query.data.split('_')[2])
    day_name = BANGLA_DAYS[day_number]
    
    # Delete all items for the day
    database.add_menu_items(day_number, day_name, [])
    
    await query.edit_message_text(
        f"{day_name} এর সম্পূর্ণ মেনু মুছে ফেলা হয়েছে।"
    )
    
    context.user_data.clear()
    return ConversationHandler.END

async def delete_numbers_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    numbers_text = update.message.text.strip()
    
    try:
        item_numbers = [int(num) for num in numbers_text.split()]
    except ValueError:
        await update.message.reply_text("ভুল ফরম্যাট। শুধুমাত্র নম্বর পাঠান (উদাহরণ: 1 2 3)")
        return ENTERING_DELETE_NUMBERS
    
    day_number = context.user_data['selected_day']
    menu_items = database.get_menu_by_day(day_number)
    
    invalid_numbers = [num for num in item_numbers if num < 1 or num > len(menu_items)]
    if invalid_numbers:
        await update.message.reply_text(
            f"ভুল নম্বর: {', '.join(map(str, invalid_numbers))}\n"
            f"দয়া করে ১ থেকে {len(menu_items)} এর মধ্যে নম্বর দিন।"
        )
        return ENTERING_DELETE_NUMBERS
    
    database.delete_menu_items(day_number, item_numbers)
    
    remaining_items = database.get_menu_by_day(day_number)
    
    if remaining_items:
        menu_list = '\n'.join([f"{i}. {item}" for i, item in enumerate(remaining_items, 1)])
        await update.message.reply_text(
            f"আইটেম মুছে ফেলা হয়েছে!\n\n"
            f"{BANGLA_DAYS[day_number]} এর নতুন মেনু:\n{menu_list}"
        )
    else:
        await update.message.reply_text(
            f"সব আইটেম মুছে ফেলা হয়েছে। {BANGLA_DAYS[day_number]} এর মেনু এখন খালি।"
        )
    
    context.user_data.clear()
    return ConversationHandler.END

async def menu_list(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("আপনার এই কমান্ড ব্যবহারের অনুমতি নেই।")
        return
    
    menus = database.get_all_menus()
    notices = database.get_all_notices()
    
    message = "📅 সপ্তাহের সম্পূর্ণ মেনু:\n\n"
    
    for day_num in range(7):
        day_name = BANGLA_DAYS[day_num]
        message += f"🔹 {day_name}:\n"
        
        if day_num in menus and menus[day_num]['items']:
            for i, item in enumerate(menus[day_num]['items'], 1):
                message += f"  {i}. {item}\n"
        else:
            message += "  (কোনো মেনু নেই)\n"
        
        message += "\n"
    
    # Add notices section
    message += "📢 নোটিশ বোর্ড:\n\n"
    if notices:
        for i, notice in enumerate(notices, 1):
            message += f"{i}. {notice['text']}\n"
    else:
        message += "(কোনো নোটিশ নেই)\n"
    
    # Add inline buttons for notice management
    keyboard = [
        [InlineKeyboardButton("➕ নোটিশ যোগ করুন", callback_data="add_notice_inline")],
        [InlineKeyboardButton("🗑️ নোটিশ মুছুন", callback_data="del_notice_inline")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(message, reply_markup=reply_markup)

async def notice_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Show notice management menu"""
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("আপনার এই কমান্ড ব্যবহারের অনুমতি নেই।")
        return
    
    notices = database.get_all_notices()
    
    message = "📢 নোটিশ ম্যানেজমেন্ট\n\n"
    
    if notices:
        message += "বর্তমান নোটিশসমূহ:\n\n"
        for i, notice in enumerate(notices, 1):
            message += f"{i}. {notice['text']}\n\n"
    else:
        message += "(কোনো নোটিশ নেই)\n\n"
    
    # Add inline buttons for notice management
    keyboard = [
        [InlineKeyboardButton("➕ নোটিশ যোগ করুন", callback_data="add_notice_inline")],
        [InlineKeyboardButton("🗑️ নোটিশ মুছুন", callback_data="del_notice_inline")],
    ]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    await update.message.reply_text(message, reply_markup=reply_markup)

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    await update.message.reply_text("অপারেশন বাতিল করা হয়েছে।")
    return ConversationHandler.END

# ===== NOTICE MANAGEMENT =====

async def add_notice_inline_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle inline button for adding notice"""
    query = update.callback_query
    await query.answer()
    
    await query.edit_message_text(
        "📢 নতুন নোটিশ যোগ করুন।\n\n"
        "নোটিশের টেক্সট পাঠান:"
    )
    return ENTERING_NOTICE

async def del_notice_inline_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle inline button for deleting notice"""
    query = update.callback_query
    await query.answer()
    
    notices = database.get_all_notices()
    
    if not notices:
        await query.edit_message_text("📢 কোনো নোটিশ নেই।")
        return ConversationHandler.END
    
    message = "📢 বর্তমান নোটিশসমূহ:\n\n"
    for i, notice in enumerate(notices, 1):
        message += f"{i}. {notice['text']}\n\n"
    
    # Add "Clear All" button
    clear_all_keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🗑️ সব নোটিশ মুছে ফেলুন", callback_data="clear_all_notices")]
    ])
    
    message += "\nকোন নোটিশ মুছতে চান? নম্বর পাঠান (উদাহরণ: 1 2 3)\n\n"
    message += "অথবা নিচের বাটন চাপুন:"
    
    await query.edit_message_text(message, reply_markup=clear_all_keyboard)
    return SELECTING_NOTICE_DELETE

async def add_notice_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("আপনার এই কমান্ড ব্যবহারের অনুমতি নেই।")
        return ConversationHandler.END
    
    await update.message.reply_text(
        "📢 নতুন নোটিশ যোগ করুন।\n\n"
        "নোটিশের টেক্সট পাঠান:"
    )
    return ENTERING_NOTICE

async def notice_received(update: Update, context: ContextTypes.DEFAULT_TYPE):
    notice_text = update.message.text.strip()
    
    if not notice_text:
        await update.message.reply_text("নোটিশ খালি হতে পারে না। আবার চেষ্টা করুন।")
        return ENTERING_NOTICE
    
    database.add_notice(notice_text)
    
    await update.message.reply_text(
        f"নোটিশ সফলভাবে যোগ করা হয়েছে!\n\n"
        f"📝 {notice_text}"
    )
    
    context.user_data.clear()
    return ConversationHandler.END

async def list_notices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("আপনার এই কমান্ড ব্যবহারের অনুমতি নেই।")
        return
    
    notices = database.get_all_notices()
    
    if not notices:
        await update.message.reply_text("📢 কোনো নোটিশ নেই।")
        return
    
    message = "📢 সকল নোটিশ:\n\n"
    for i, notice in enumerate(notices, 1):
        message += f"{i}. {notice['text']}\n\n"
    
    await update.message.reply_text(message)

async def del_notice_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update.effective_user.id):
        await update.message.reply_text("আপনার এই কমান্ড ব্যবহারের অনুমতি নেই।")
        return ConversationHandler.END
    
    notices = database.get_all_notices()
    
    if not notices:
        await update.message.reply_text("📢 কোনো নোটিশ নেই।")
        return ConversationHandler.END
    
    message = "📢 বর্তমান নোটিশসমূহ:\n\n"
    for i, notice in enumerate(notices, 1):
        message += f"{i}. {notice['text']}\n\n"
    
    # Add "Clear All" button
    clear_all_keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🗑️ সব নোটিশ মুছে ফেলুন", callback_data="clear_all_notices")]
    ])
    
    message += "\nকোন নোটিশ মুছতে চান? নম্বর পাঠান (উদাহরণ: 1 2 3)\n\n"
    message += "অথবা নিচের বাটন চাপুন:"
    
    await update.message.reply_text(message, reply_markup=clear_all_keyboard)
    return SELECTING_NOTICE_DELETE

async def clear_all_notices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    
    database.clear_all_notices()
    
    await query.edit_message_text("সব নোটিশ মুছে ফেলা হয়েছে।")
    
    context.user_data.clear()
    return ConversationHandler.END

async def delete_notice_numbers(update: Update, context: ContextTypes.DEFAULT_TYPE):
    numbers_text = update.message.text.strip()
    
    try:
        notice_numbers = [int(num) for num in numbers_text.split()]
    except ValueError:
        await update.message.reply_text("ভুল ফরম্যাট। শুধুমাত্র নম্বর পাঠান (উদাহরণ: 1 2 3)")
        return SELECTING_NOTICE_DELETE
    
    notices = database.get_all_notices()
    
    invalid_numbers = [num for num in notice_numbers if num < 1 or num > len(notices)]
    if invalid_numbers:
        await update.message.reply_text(
            f"ভুল নম্বর: {', '.join(map(str, invalid_numbers))}\n"
            f"দয়া করে ১ থেকে {len(notices)} এর মধ্যে নম্বর দিন।"
        )
        return SELECTING_NOTICE_DELETE
    
    # Get notice IDs to delete
    notice_ids = [notices[num - 1]['id'] for num in notice_numbers]
    
    for notice_id in notice_ids:
        database.delete_notice(notice_id)
    
    remaining_notices = database.get_all_notices()
    
    if remaining_notices:
        message = "নোটিশ মুছে ফেলা হয়েছে!\n\n📢 বাকি নোটিশ:\n\n"
        for i, notice in enumerate(remaining_notices, 1):
            message += f"{i}. {notice['text']}\n\n"
        await update.message.reply_text(message)
    else:
        await update.message.reply_text("সব নোটিশ মুছে ফেলা হয়েছে।")
    
    context.user_data.clear()
    return ConversationHandler.END

def main():
    if not TELEGRAM_TOKEN:
        print("Error: TELEGRAM_BOT_TOKEN not found in .env file")
        print("Please create a .env file with your bot token:")
        print("TELEGRAM_BOT_TOKEN=your_token_here")
        return
    
    database.init_db()
    
    application = Application.builder().token(TELEGRAM_TOKEN).build()
    
    # Set bot commands menu
    from telegram import BotCommand
    async def post_init(application: Application) -> None:
        await application.bot.set_my_commands([
            BotCommand("menu", "নতুন মেনু যোগ করুন"),
            BotCommand("delete", "মেনু মুছে ফেলুন"),
            BotCommand("list", "সপ্তাহের সব মেনু দেখুন"),
            BotCommand("notice", "নোটিশ ম্যানেজমেন্ট"),
            BotCommand("cancel", "বর্তমান অপারেশন বাতিল করুন"),
        ])
    
    application.post_init = post_init
    
    add_menu_handler = ConversationHandler(
        entry_points=[CommandHandler('menu', add_menu_start)],
        states={
            SELECTING_DAY_ADD: [CallbackQueryHandler(day_selected_for_add, pattern='^day_')],
            ENTERING_MENU: [MessageHandler(filters.TEXT & ~filters.COMMAND, menu_received)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    
    del_menu_handler = ConversationHandler(
        entry_points=[CommandHandler('delete', del_menu_start)],
        states={
            SELECTING_DAY_DELETE: [CallbackQueryHandler(day_selected_for_delete, pattern='^day_')],
            ENTERING_DELETE_NUMBERS: [
                CallbackQueryHandler(clear_all_menu, pattern='^clear_all_'),
                MessageHandler(filters.TEXT & ~filters.COMMAND, delete_numbers_received)
            ],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    
    add_notice_handler = ConversationHandler(
        entry_points=[
            CommandHandler('add_notice', add_notice_start),
            CallbackQueryHandler(add_notice_inline_callback, pattern='^add_notice_inline$')
        ],
        states={
            ENTERING_NOTICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, notice_received)],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    
    del_notice_handler = ConversationHandler(
        entry_points=[
            CommandHandler('del_notice', del_notice_start),
            CallbackQueryHandler(del_notice_inline_callback, pattern='^del_notice_inline$')
        ],
        states={
            SELECTING_NOTICE_DELETE: [
                CallbackQueryHandler(clear_all_notices, pattern='^clear_all_notices$'),
                MessageHandler(filters.TEXT & ~filters.COMMAND, delete_notice_numbers)
            ],
        },
        fallbacks=[CommandHandler('cancel', cancel)],
    )
    
    application.add_handler(CommandHandler('start', start))
    application.add_handler(add_menu_handler)
    application.add_handler(del_menu_handler)
    application.add_handler(CommandHandler('list', menu_list))
    application.add_handler(CommandHandler('notice', notice_menu))
    application.add_handler(add_notice_handler)
    application.add_handler(del_notice_handler)
    application.add_handler(CommandHandler('list_notices', list_notices))
    
    print("Bot is running...")
    application.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == '__main__':
    main()
