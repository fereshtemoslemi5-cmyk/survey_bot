import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import json
import os
from flask import Flask
import threading

# --- بخش وب‌سرور برای Render ---
app = Flask(__name__)

@app.route('/')
def health_check():
    return "Bot is running", 200

def run_web_server():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

threading.Thread(target=run_web_server, daemon=True).start()
# ---------------------------------

TOKEN = "9250763394:AAEDau3UxgALTXUcT048FkjeftMbgka2jGI"
bot = telebot.TeleBot(TOKEN)

FILE_NAME = "survey_results.json"

def save_survey(user_id, name, rating, feedback):
    try:
        with open(FILE_NAME, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        data = []

    data.append({
        "user_id": user_id,
        "name": name,
        "rating": rating,
        "feedback": feedback
    })

    with open(FILE_NAME, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

user_answers = {}

@bot.message_handler(commands=['start'])
def send_welcome(message):
    user_answers[message.from_user.id] = {}
    bot.reply_to(message, "سلام! به ربات نظرسنجی خوش آمدید. لطفاً اسم خودتون رو وارد کنید:")
    bot.register_next_step_handler(message, get_name)

def get_name(message):
    if message.text.startswith('/'):
        bot.reply_to(message, "لطفاً اسم خودتون رو وارد کنید (نه دستور):")
        bot.register_next_step_handler(message, get_name)
        return
    
    user_answers[message.from_user.id]['name'] = message.text
    
    markup = InlineKeyboardMarkup(row_width=5)
    buttons = [InlineKeyboardButton(str(i), callback_data=f"rate_{i}") for i in range(1, 6)]
    markup.add(*buttons)
    
    bot.reply_to(message, "ممنون! لطفاً از ۱ تا ۵ به خدمات ما امتیاز بدید:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('rate_'))
def get_rating(call):
    rating = call.data.split('_')[1]
    user_answers[call.from_user.id]['rating'] = rating
    
    bot.answer_callback_query(call.id)
    bot.edit_message_text(f"شما امتیاز {rating} رو انتخاب کردید.", call.message.chat.id, call.message.message_id)
    bot.send_message(call.from_user.id, "لطفاً نظر خودتون رو هم بنویسید (یا کلمه 'نه' رو بفرستید):")
    bot.register_next_step_handler(call.message, get_feedback)

def get_feedback(message):
    user_id = message.from_user.id
    feedback = message.text
    if feedback.strip().lower() == "نه":
        feedback = "بدون نظر"
    
    user_answers[user_id]['feedback'] = feedback
    
    save_survey(user_id, user_answers[user_id]['name'], user_answers[user_id]['rating'], feedback)
    
    bot.reply_to(message, "✅ ممنون از وقتی که گذاشتید! نظر شما ثبت شد. روز خوبی داشته باشید! 🌹")
    del user_answers[user_id]

# --- دستور مخفی برای دیدن نتایج (فقط مغازه‌دار) ---
@bot.message_handler(commands=['results'])
def show_results(message):
    try:
        with open(FILE_NAME, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        bot.reply_to(message, "هنوز هیچ نظری ثبت نشده.")
        return

    if not data:
        bot.reply_to(message, "هنوز هیچ نظری ثبت نشده.")
        return

    ratings = [int(item['rating']) for item in data]
    avg_rating = sum(ratings) / len(ratings)

    result_text = f"📊 نتایج نظرسنجی:\n\n"
    result_text += f"تعداد کل نظرات: {len(data)}\n"
    result_text += f"میانگین امتیاز: {avg_rating:.1f} از ۵\n\n"
    result_text += "آخرین نظرات:\n"
    for item in data[-5:]:
        result_text += f"- {item['name']}: {item['rating']} ⭐ - {item['feedback']}\n"

    bot.reply_to(message, result_text)

print("Robat roshan shod!")
bot.infinity_polling()
