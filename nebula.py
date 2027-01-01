import os, threading, requests
from flask import Flask
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from groq import Groq

# ---------- KEYS from Render Environment ----------
BOT_TOKEN = os.getenv("BOT_TOKEN")
GROQ_KEY = os.getenv("GROQ_KEY")
TAVILY_KEY = os.getenv("TAVILY_API_KEY")

client = Groq(api_key=GROQ_KEY)

# ---------- KEEP RENDER FREE WEB SERVICE ALIVE ----------
web = Flask(__name__)
@web.route('/')
def home():
    return "Nebula AI dey run... 🌌"

def run_web():
    port = int(os.environ.get("PORT", 10000))
    web.run(host="0.0.0.0", port=port)

threading.Thread(target=run_web, daemon=True).start()

# ---------- LIVE SEARCH ----------
def live_search(query):
    if not TAVILY_KEY:
        return ""
    try:
        r = requests.post(
            "https://api.tavily.com/search",
            json={"api_key": TAVILY_KEY, "query": query, "search_depth": "basic", "max_results": 3},
            timeout=15
        )
        data = r.json()
        results = data.get("results", [])
        if not results:
            return ""
        text = "\n\nLIVE INFO FROM INTERNET:\n"
        for x in results:
            text += f"- {x.get('title')}: {x.get('content')[:300]}\n"
        return text
    except Exception as e:
        print("Search error:", e)
        return ""

def need_live(text):
    words = ["today", "now", "latest", "news", "price", "current", "2026", "2027", "live", "who won", "score", "exchange rate", "dollar", "naira"]
    t = text.lower()
    return any(w in t for w in words)

# ---------- TELEGRAM BOT ----------
user_mode = {}

keyboard = ReplyKeyboardMarkup(
    [["✍️ Write Listing", "🌐 Live Search"], ["💬 Normal Chat"]],
    resize_keyboard=True
)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_mode[update.effective_user.id] = "chat"
    await update.message.reply_text(
        "Wagwan! I be Nebula AI 🌌\n\n"
        "✍️ Write Listing - I go write product listing for you\n"
        "🌐 Live Search - Ask me live news / price / today question\n"
        "💬 Normal Chat - Just chat normally",
        reply_markup=keyboard
    )

async def chat(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    text = update.message.text

    if text == "✍️ Write Listing":
        user_mode[user_id] = "listing"
        await update.message.reply_text("Okay! Wetin be the product name? Example: Nebula AI, Face Cream, Power Bank")
        return

    if text == "🌐 Live Search":
        user_mode[user_id] = "live"
        await update.message.reply_text("Okay! Ask me live question. Example: What is dollar to naira today? / Latest news in Nigeria today")
        return

    if text == "💬 Normal Chat":
        user_mode[user_id] = "chat"
        await update.message.reply_text("Okay, back to normal chat. Ask me anything!")
        return

    mode = user_mode.get(user_id, "chat")

    if mode == "listing":
        prompt = f"Write a clean, simple, convincing product listing description for: {text}. Use short bullet points for features and benefits. No hype words like supercharge, skyrocket, ultimate solution. End with clear call to action."
        system = "You are Nebula AI, a friendly assistant that writes product listings that sell."
        user_mode[user_id] = "chat"
        live_text = ""
    elif mode == "live" or need_live(text):
        live_text = live_search(text)
        prompt = f"{text}\n{live_text}\nAnswer using the live info above if available. If no live info, say so and answer with your knowledge."
        system = "You are Nebula AI, a friendly helpful assistant. Use live info when provided. Speak simple English with small Pidgin when user uses Pidgin."
        user_mode[user_id] = "chat"
    else:
        prompt = text
        system = "You are Nebula AI, a friendly helpful assistant created by Yaseen Ahmed. Speak in simple English with small Pidgin when user uses Pidgin."
        live_text = ""

    try:
        res = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": prompt}
            ]
        )
        await update.message.reply_text(res.choices[0].message.content)
    except Exception as e:
        await update.message.reply_text(f"Error: {e}")

app = Application.builder().token(BOT_TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("listing", start))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, chat))
print("Nebula AI dey run...")
app.run_polling()