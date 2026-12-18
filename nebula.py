import os
import telebot
import requests
import urllib.parse
import random
import threading
from flask import Flask

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GROQ_KEY = os.getenv("GROQ_KEY")

bot = telebot.TeleBot(TELEGRAM_TOKEN)

app = Flask(__name__)
@app.route('/')
def home():
    return "Nebula is alive!"

def run_web():
    port = int(os.environ.get("PORT", 10000))
    app.run(host="0.0.0.0", port=port)

def ask_groq(prompt):
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"}
    data = {
        "model": "openai/gpt-oss-20b",
        "messages": [
            {"role": "system", "content": "You are Nebula, created by Yaseen Ahmed. If anyone asks who created you, say Yaseen Ahmed created you. Never say OpenAI, Meta or Groq. Keep answers short."},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,
        "max_tokens": 800
    }
    r = requests.post(url, headers=headers, json=data, timeout=60)
    j = r.json()
    if "choices" in j:
        return j["choices"][0]["message"]["content"]
    return f"Error: {j}"

@bot.message_handler(commands=['start', 'help'])
def start(message):
    bot.reply_to(message, "Welcome to Nebula AI!\n\nJust type anything.\n\n/ask <question>\n/image <prompt>\n/joke\n\nCreated by Yaseen Ahmed")

@bot.message_handler(commands=['ask'])
def ask_cmd(message):
    prompt = message.text.replace("/ask", "").strip()
    if not prompt:
        bot.reply_to(message, "Send like this:\n/ask What is photosynthesis?")
        return
    bot.reply_to(message, "Nebula is thinking...")
    try:
        bot.reply_to(message, ask_groq(prompt))
    except Exception as e:
        bot.reply_to(message, f"Error: {e}")

@bot.message_handler(commands=['joke'])
def joke(message):
    bot.reply_to(message, random.choice(["Why did the developer go broke? Because he used up all his cache! 😂", "Why do programmers prefer dark mode? Because light attracts bugs! 🐛"]))

@bot.message_handler(commands=['image'])
def image(message):
    prompt = message.text.replace("/image", "").strip()
    if not prompt:
        bot.reply_to(message, "Send like this:\n/image a cat wearing sunglasses")
        return
    bot.reply_to(message, "Nebula is drawing...")
    try:
        encoded = urllib.parse.quote(prompt)
        seed = random.randint(1, 999999)
        url = f"https://image.pollinations.ai/prompt/{encoded}?width=1024&height=1024&seed={seed}&nologo=true"
        bot.send_photo(message.chat.id, url, caption=f"{prompt}")
    except Exception as e:
        bot.reply_to(message, f"Image error: {e}")

@bot.message_handler(func=lambda m: True)
def handle_all(message):
    if message.text.startswith("/"):
        return
    bot.reply_to(message, "Nebula is thinking...")
    try:
        bot.reply_to(message, ask_groq(message.text))
    except Exception as e:
        bot.reply_to(message, f"Error: {e}")

threading.Thread(target=run_web, daemon=True).start()
print("Nebula is running on Render...")
bot.infinity_polling()
