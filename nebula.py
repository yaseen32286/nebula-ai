import os
import telebot
import requests
import urllib.parse
import random

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
GROQ_KEY = os.getenv("GROQ_KEY")
TAVILY_KEY = os.getenv("TAVILY_API_KEY")

bot = telebot.TeleBot(TELEGRAM_TOKEN)

def search_live(query):
    try:
        r = requests.post("https://api.tavily.com/search",
            headers={"Content-Type": "application/json"},
            json={"api_key": TAVILY_KEY, "query": query, "max_results": 3, "search_depth": "basic", "include_answer": True},
            timeout=30)
        j = r.json()
        if j.get("answer"):
            return j["answer"]
        out = ""
        for res in j.get("results", [])[:3]:
            out += f"\n- {res['title']}: {res['content'][:200]}"
        return out if out else "No live result found."
    except Exception as e:
        return f"Search error: {e}"

def ask_groq(prompt, live_info=""):
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {GROQ_KEY}", "Content-Type": "application/json"}
    full = prompt
    if live_info:
        full = f"Use this live info to answer: {live_info}\n\nQuestion: {prompt}"
    data = {
        "model": "openai/gpt-oss-20b",
        "messages": [
            {"role": "system", "content": "You are Nebula, a helpful AI. You were created by Yaseen Ahmed with the help of Meta AI, OpenAI, Groq, and Tavily. If asked who created you, say: I was created by Yaseen Ahmed with the help of Meta AI, OpenAI, Groq, and Tavily. Keep answers short and in simple normal English."},
            {"role": "user", "content": full}
        ],
        "temperature": 0.7,
        "max_tokens": 800
    }
    r = requests.post(url, headers=headers, json=data, timeout=60)
    j = r.json()
    if "choices" in j:
        return j["choices"][0]["message"]["content"]
    return f"Groq Error: {j}"

@bot.message_handler(commands=['start', 'help'])
def start(message):
    bot.reply_to(message, "Welcome to Nebula AI!\n\nJust type anything.\n\n/search <anything> - Live search\n/ask <question> - Ask me\n/joke - Joke\n/image <prompt> - Image\n\nCreated by Yaseen Ahmed with the help of Meta AI, OpenAI, Groq, and Tavily", parse_mode="Markdown")

@bot.message_handler(commands=['search'])
def search_cmd(message):
    q = message.text.replace("/search", "").strip()
    if not q:
        bot.reply_to(message, "Send like this:\n/search latest news in Nigeria")
        return
    bot.reply_to(message, "Searching live...")
    live = search_live(q)
    answer = ask_groq(q, live)
    bot.reply_to(message, answer)

@bot.message_handler(commands=['ask'])
def ask(message):
    prompt = message.text.replace("/ask", "").strip()
    if not prompt:
        bot.reply_to(message, "Send like this:\n/ask What is photosynthesis?")
        return
    bot.reply_to(message, "Thinking...")
    low = prompt.lower()
    if any(w in low for w in ["news", "today", "latest", "current", "now", "price", "score", "2026"]):
        live = search_live(prompt)
        answer = ask_groq(prompt, live)
    else:
        answer = ask_groq(prompt)
    bot.reply_to(message, answer)

@bot.message_handler(commands=['joke'])
def joke(message):
    jokes = ["Why did the developer go broke? Because he used up all his cache!", "Why do programmers prefer dark mode? Because light attracts bugs!", "What do you call a fish without eyes? A fsh!"]
    bot.reply_to(message, random.choice(jokes))

@bot.message_handler(commands=['image'])
def make_image(message):
    prompt = message.text.replace("/image", "").strip()
    if not prompt:
        bot.reply_to(message, "Send like this:\n/image a cat wearing sunglasses")
        return
    bot.reply_to(message, "Drawing...")
    encoded = urllib.parse.quote(prompt)
    seed = random.randint(1, 999999)
    url = f"https://image.pollinations.ai/prompt/{encoded}?width=1024&height=1024&seed={seed}&nologo=true"
    bot.send_photo(message.chat.id, url, caption=f"{prompt}")

@bot.message_handler(func=lambda m: True)
def handle_all(message):
    if message.text.startswith("/"):
        return
    message.text = "/ask " + message.text
    ask(message)

print("Nebula AI with live search is running...")
bot.infinity_polling()
