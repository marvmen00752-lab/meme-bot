import os
import random
import logging
import asyncio
from threading import Thread
from flask import Flask, request, jsonify
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler

# === НАСТРОЙКИ ===
TOKEN = "СЮДА_ВСТАВЬ_СВОЙ_ТОКЕН"  # Замени на свой токен
PORT = int(os.environ.get("PORT", 5000))

logging.basicConfig(level=logging.INFO)

# === Flask веб-сервер для Render ===
app = Flask(__name__)

@app.route('/')
def home():
    return "Бот работает!"

@app.route('/health')
def health():
    return "OK", 200

@app.route('/webhook', methods=['POST'])
def webhook():
    """Telegram будет присылать обновления сюда"""
    try:
        update = Update.de_json(request.get_json(force=True), telegram_app.bot)
        telegram_app.update_queue.put_nowait(update)
        return 'OK', 200
    except Exception as e:
        logging.error(f"Webhook error: {e}")
        return 'ERROR', 500

# === Логика бота (та же самая) ===
async def start(update: Update, context):
    user = update.effective_user
    await update.message.reply_text(
        f"Привет, {user.first_name}! 👋\n\n"
        f"Я — бот с мемами 🖼️\n"
        f"Отправь /meme — получи порцию смеха"
    )

async def send_meme(update: Update, context):
    memes_folder = "memes"
    
    if not os.path.exists(memes_folder):
        os.makedirs(memes_folder)
        await update.message.reply_text("📁 Папка с мемами пока пуста! Добавьте картинки.")
        return
    
    all_memes = [f for f in os.listdir(memes_folder) 
                 if f.endswith(('.jpg', '.jpeg', '.png', '.gif'))]
    
    if not all_memes:
        await update.message.reply_text("😔 Нет мемов! Добавьте картинки в папку 'memes'")
        return
    
    random_meme = random.choice(all_memes)
    meme_path = os.path.join(memes_folder, random_meme)
    
    keyboard = [[InlineKeyboardButton("🔄 Ещё мем", callback_data="next_meme")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    with open(meme_path, 'rb') as photo:
        await update.message.reply_photo(photo=photo, caption="🎉 Вот ваш мем!", reply_markup=reply_markup)

async def button_handler(update: Update, context):
    query = update.callback_query
    await query.answer()
    
    memes_folder = "memes"
    all_memes = [f for f in os.listdir(memes_folder) 
                 if f.endswith(('.jpg', '.jpeg', '.png', '.gif'))]
    
    if not all_memes:
        await query.edit_message_text("😔 Нет мемов в папке!")
        return
    
    random_meme = random.choice(all_memes)
    meme_path = os.path.join(memes_folder, random_meme)
    
    keyboard = [[InlineKeyboardButton("🔄 Ещё мем", callback_data="next_meme")]]
    reply_markup = InlineKeyboardMarkup(keyboard)
    
    with open(meme_path, 'rb') as photo:
        await query.message.reply_photo(photo=photo, caption="🎉 Ещё мем!", reply_markup=reply_markup)

def run_telegram():
    """Запускает Telegram бота в отдельном потоке"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    
    global telegram_app
    telegram_app = Application.builder().token(TOKEN).build()
    
    telegram_app.add_handler(CommandHandler("start", start))
    telegram_app.add_handler(CommandHandler("meme", send_meme))
    telegram_app.add_handler(CallbackQueryHandler(button_handler))
    
    # Используем polling (проще для старта)
    telegram_app.run_polling()

def main():
    # Запускаем Telegram бота в фоновом потоке
    bot_thread = Thread(target=run_telegram)
    bot_thread.start()
    
    # Запускаем Flask сервер (для Render)
    app.run(host='0.0.0.0', port=PORT)

if __name__ == "__main__":
    main()