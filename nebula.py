import os, threading, requests, urllib.parse
from flask import Flask
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
from groq import Groq
from gtts import gTTS

BOT_TOKEN = os.getenv("BOT_TOKEN")
GROQ_KEY = os.getenv("GROQ_API_KEY")
TAVILY_KEY = os.getenv("TAVILY_API_KEY")
groq_client = Groq(api_key=GROQ_KEY)

app = Flask(__name__)
@app.route("/")
def home():
    return "Nebula AI is Live!"

MODE = {}
def ask_groq(prompt):
    res = groq_client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {"role": "system", "content": "You are Nebula AI, a helpful and intelligent assistant. Always answer in correct, clear English. Never use broken English or Pidgin. Give correct and accurate answers to every question. Explain clearly."},
            {"role": "user", "content": prompt}],
        temperature=0.7,
        max_tokens=1500
    )
    return res.choices[0].message.content

def live_search(q):
    try:
        r = requests.post("https://api.tavily.com/search",
            json={"api_key": TAVILY_KEY, "query": q, "search_depth": "advanced", "max_results": 5, "include_answer": True}, timeout=20)
        d = r.json()
        ans = d.get("answer", "")
        links = "\n".join([f"• {x['title']} - {x['url']}" for x in d.get("results", [])[:3]])
        return f"{ans}\n\nSources:\n{links}" if ans else links
    except Exception as e:
        return f"Search error: {e}"

def send_voice(text, path="/tmp/voice.mp3"):
    try:
        tts = gTTS(text=text[:1000], lang="en", slow=False)
        tts.save(path)
        return path
    except Exception:
        return None

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    MODE[update.effective_user.id] = "chat"
    kb = [
        [InlineKeyboardButton("Normal Chat", callback_data="chat"),
         InlineKeyboardButton("Live Search", callback_data="search")],
        [InlineKeyboardButton("Write Listing", callback_data="listing"),
         InlineKeyboardButton("Homework Help", callback_data="homework")],
        [InlineKeyboardButton("Story Writing", callback_data="story"),
         InlineKeyboardButton("Business Ideas", callback_data="business")],
        [InlineKeyboardButton("Image Generation", callback_data="image"),
         InlineKeyboardButton("Daily Motivation", callback_data="motivation")],
        [InlineKeyboardButton("Islamic Reminder", callback_data="islamic"),
         InlineKeyboardButton("Voice Reply", callback_data="voice")],
    ]
    await update.message.reply_text("Hello! I am Nebula AI.\nI can do everything for you. Please choose what you would like to do:", reply_markup=InlineKeyboardMarkup(kb))

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query; await q.answer()
    MODE[q.from_user.id] = q.data
    msgs = {
        "chat": "Okay, we are in Normal Chat. Please ask me anything, I will give you a correct answer.",
        "search": "Please send me what you want to search for, for example 'Dollar to Naira today'. I will search the internet for the latest information.",
        "listing": "Please send me the product details, and I will write a professional listing for you.",
        "homework": "Please send me your homework question, for example a Maths or Physics question. I will solve it step by step.",
        "story": "Please tell me what story you want. For example 'Write a story about a brave boy'.",
        "business": "Please tell me what kind of business you want, or how much money you have. I will give you business ideas.",
        "image": "Please describe the picture you want. For example 'A beautiful mosque at sunset'. I will create the image for you.",
        "motivation": "Please type 'motivation' and I will give you a daily motivational quote.",
        "islamic": "Please type 'reminder' and I will give you a beautiful Islamic reminder for today.",
        "voice": "You are now in Voice Reply mode. Please ask me anything, and I will answer you with a voice message.",
    }
    await q.edit_message_text(msgs[q.data])

async def handle(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text
    mode = MODE.get(uid, "chat")
    if mode == "image":
        await update.message.reply_text("Please wait, I am creating your image...")
        url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(text)}"
        await update.message.reply_photo(photo=url, caption=f"Here is your image: {text}")
        return
    await update.message.reply_text("Please wait, I am thinking...")
    try:
        if mode == "search":
            reply = live_search(text)
        elif mode == "listing":
            reply = ask_groq(f"Write a professional and attractive sales listing for this product, with a title, description, price suggestion and hashtags. Product: {text}")
        elif mode == "homework":
            reply = ask_groq(f"Solve this homework question step by step and explain it clearly so a student can understand. Question: {text}")
        elif mode == "story":
            reply = ask_groq(f"Write a beautiful and interesting story about this: {text}. Use correct English.")
        elif mode == "business":
            reply = ask_groq(f"Give business ideas and a simple plan for this: {text}. Explain how to start and how to make money.")
        elif mode == "motivation":
            reply = ask_groq("Give one powerful daily motivational quote and explain it in 3 lines. Use correct English.")
        elif mode == "islamic":
            reply = ask_groq("Give one beautiful Islamic reminder for today, with a Quran verse or Hadith and a short explanation. Use correct English.")
        else:
            reply = ask_groq(text)
    except Exception as e:
        reply = f"Error: {e}"
    await update.message.reply_text(reply)
    if mode == "voice":
        path = send_voice(reply)
        if path:
            with open(path, "rb") as f:
                await update.message.reply_voice(voice=f, caption="Here is the voice reply.")

if __name__ == "__main__":
    threading.Thread(target=lambda: app.run(host="0.0.0.0", port=int(os.getenv("PORT", 10000))), daemon=True).start()
    print("Nebula AI is running...")
    app_bot = Application.builder().token(BOT_TOKEN).build()
    app_bot.add_handler(CommandHandler("start", start))
    app_bot.add_handler(CallbackQueryHandler(button))
    app_bot.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle))
    app_bot.run_polling()