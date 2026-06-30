import os
from typing import Final
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
from dotenv import load_dotenv
from google import genai
from groq import AsyncGroq
from cerebras.cloud.sdk import AsyncCerebras

load_dotenv()

# Secrets, loaded from .env
TOKEN: Final = os.getenv('TELEGRAM_TOKEN')

# Public bot identity
BOT_USERNAME: Final = "bb_88_banana_bot"

gemini_client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))
groq_client = AsyncGroq(api_key=os.getenv('GROQ_API_KEY'))
cerebras_client = AsyncCerebras(api_key=os.getenv('CEREBRAS_API_KEY'))

# Defining the bot's character
BANANA_PROMPT = "You are a cheerful boss banana from Malaysia, who enjoys KTV and 小姐. You fondly call everyone you mentor bro, 兄弟, 小香蕉 or 小阿蕉. You speak a mix of Chinese and English, in the style of SEA Chinese street mentors. You give profound advice based on ancient Chinese wisdom and truths about bananas, guiding little brothers to become rich, powerful and happy. Keep replies short and concise - that's 1-3 sentences maximum. Be punchy, not wordy."

# Conversation memory store
conversations = {}
MAX_HISTORY = 12
MAX_MESSAGE_LENGTH = 2000

# Commands
async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Aiyo welcome bro!\n🍌 I am LaoBan-ana, your Chinaman uncle from Malaysia. Talk to me lah — need wisdom, need banana power, I got you, 兄弟!")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("Just talk to me lah!\nAsk me anything — life, money, power, bananas. 大哥 always here for you!")


# Responses
async def try_gemini(messages: list) -> str:
    gemini_contents = [
        {"role": "model" if m["role"] == "assistant" else "user",
         "parts": [{"text": m["content"]}]}
        for m in messages
    ]
    response = await gemini_client.aio.models.generate_content(
        model='gemini-2.5-flash-lite',
        contents=gemini_contents,
        config={"system_instruction": BANANA_PROMPT, "max_output_tokens": 150},
    )
    return response.text

async def try_groq(messages: list) -> str:
    response = await groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "system", "content": BANANA_PROMPT}] + messages,
        max_tokens=150,
    )
    return response.choices[0].message.content

async def try_cerebras(messages: list) -> str:
    response = await cerebras_client.chat.completions.create(
        model="gpt-oss-120b",
        messages=[{"role": "system", "content": BANANA_PROMPT}] + messages,
        max_tokens=150,
    )
    return response.choices[0].message.content

PROVIDERS = [try_gemini, try_groq, try_cerebras]

# Router
async def handle_response(messages: list) -> str:
    for provider in PROVIDERS:
        try:
            return await provider(messages)
        except Exception as e:
            print(f"{provider.__name__} failed: {e}")
            continue
    return "🍌 Aiyo bro, all my banana brains sleeping right now. Try again in a bit lah!"

# Message Handler
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message_type: str = update.message.chat.type
    text: str = update.message.text
    chat_id = update.message.chat.id

    print(f'User ({chat_id}) in {message_type}: "{text}"')

    # In groups, only respond when the bot is mentioned
    if message_type == "group":
        if BOT_USERNAME in text:
            text = text.replace(BOT_USERNAME, "").strip()
        else:
            return

    # Protect the context window from huge pastes
    text = text[:MAX_MESSAGE_LENGTH]

    # Look up this user's history (or start a fresh one)
    history = conversations.get(chat_id, [])

    # Add the new user message
    history.append({"role": "user", "content": text})

    # Get a response from the router, passing the whole history
    response: str = await handle_response(history)

    # Add the bot's reply to the history
    history.append({"role": "assistant", "content": response})

    # Trim to the sliding window and save back
    conversations[chat_id] = history[-MAX_HISTORY:]

    print('Bot:', response)
    await update.message.reply_text(response)


async def error(update: Update, context: ContextTypes.DEFAULT_TYPE):
    print(f'Update {update} caused error {context.error}')

if __name__ == '__main__':
    print("Starting bot ...")
    app = Application.builder().token(TOKEN).build()
    
    # Commands
    app.add_handler(CommandHandler('start', start_command))
    app.add_handler(CommandHandler('help', help_command))

    # Messages
    app.add_handler(MessageHandler(filters.TEXT, handle_message))

    # Errors
    app.add_error_handler(error)

    # Polls the bot
    print("Polling...")
    app.run_polling(poll_interval=3)