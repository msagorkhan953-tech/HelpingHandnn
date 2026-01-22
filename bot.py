import json, secrets, datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler,
    MessageHandler, CallbackQueryHandler,
    ContextTypes, filters
)

CFG = "config.json"

def load():
    with open(CFG, "r", encoding="utf-8") as f:
        return json.load(f)

def save(c):
    with open(CFG, "w", encoding="utf-8") as f:
        json.dump(c, f, indent=2, ensure_ascii=False)

def owner(uid, c):
    return uid == c["OWNER_ID"]

# ───── START ─────
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    c = load()
    c["STATS"]["TOTAL_USERS"] += 1
    save(c)

    text = "🤖 Secure Personal Assistant\n\nআমি আপনার হয়ে রিপ্লাই দিচ্ছি"
    if c["BANNER_ON"]:
        await update.message.reply_photo(c["BANNER_IMAGE"], caption=text)
    else:
        await update.message.reply_text(text)

# ───── ADMIN ─────
async def admin(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not owner(update.effective_user.id, load()):
        return
    await update.message.reply_text("🔐 /login MASTER_API_KEY")

async def login(update: Update, context: ContextTypes.DEFAULT_TYPE):
    c = load()
    if not owner(update.effective_user.id, c):
        return

    if not context.args or context.args[0] != c["MASTER_API_KEY"]:
        await update.message.reply_text("❌ Invalid Key")
        return

    kb = [
        [InlineKeyboardButton("🟢 Online", "online"),
         InlineKeyboardButton("🔴 Offline", "offline")],

        [InlineKeyboardButton("▶️ Assistant ON", "a_on"),
         InlineKeyboardButton("⏹️ Assistant OFF", "a_off")],

        [InlineKeyboardButton("💬 AutoReply ON", "r_on"),
         InlineKeyboardButton("💤 AutoReply OFF", "r_off")],

        [InlineKeyboardButton("🖼️ Banner ON", "b_on"),
         InlineKeyboardButton("❌ Banner OFF", "b_off")],

        [InlineKeyboardButton("📢 Ads ON", "ads_on"),
         InlineKeyboardButton("🚫 Ads OFF", "ads_off")],

        [InlineKeyboardButton("📊 Stats", "stats"),
         InlineKeyboardButton("🛑 Lock All", "lock")],

        [InlineKeyboardButton("🔑 Generate 3 Keys", "gen")]
    ]

    await update.message.reply_text(
        "✅ Advanced Admin Board",
        reply_markup=InlineKeyboardMarkup(kb)
    )

# ───── BUTTON HANDLER ─────
async def buttons(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    c = load()

    if not owner(q.from_user.id, c):
        await q.answer("Denied", show_alert=True)
        return

    d = q.data

    if d == "online": c["BOT_STATUS"] = "online"
    if d == "offline": c["BOT_STATUS"] = "offline"

    if d == "a_on": c["ASSISTANT_ON"] = True
    if d == "a_off": c["ASSISTANT_ON"] = False

    if d == "r_on": c["AUTO_REPLY"] = True
    if d == "r_off": c["AUTO_REPLY"] = False

    if d == "b_on": c["BANNER_ON"] = True
    if d == "b_off": c["BANNER_ON"] = False

    if d == "ads_on": c["ADS_ON"] = True
    if d == "ads_off": c["ADS_ON"] = False

    if d == "lock":
        c["ASSISTANT_ON"] = False
        c["AUTO_REPLY"] = False
        c["ADS_ON"] = False

    if d == "stats":
        s = c["STATS"]
        await q.message.reply_text(
            f"📊 Bot Stats\n\n👥 Users: {s['TOTAL_USERS']}\n💬 Messages: {s['TOTAL_MESSAGES']}"
        )

    if d == "gen":
        keys = [secrets.token_hex(16) for _ in range(3)]
        txt = "🔐 3-Layer API Keys\n\n" + "\n".join(keys)
        await context.bot.send_message(c["LOG_CHANNEL_ID"], txt)

    save(c)
    await q.answer("Updated")

# ───── AUTO REPLY ─────
async def reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    c = load()
    if not c["ASSISTANT_ON"] or not c["AUTO_REPLY"]:
        return

    c["STATS"]["TOTAL_MESSAGES"] += 1
    save(c)

    msg = c["ONLINE_MESSAGE"] if c["BOT_STATUS"] == "online" else c["OFFLINE_MESSAGE"]

    if c["BANNER_ON"]:
        await update.message.reply_photo(c["BANNER_IMAGE"], caption=msg)
    else:
        await update.message.reply_text(msg)

    user = update.effective_user
    log = (
        f"👤 {user.full_name}\n"
        f"🆔 {user.id}\n"
        f"@{user.username}\n"
        f"💬 {update.message.text}\n"
        f"⏰ {datetime.datetime.now()}"
    )
    await context.bot.send_message(c["LOG_CHANNEL_ID"], log)

# ───── RUN ─────
app = ApplicationBuilder().token(load()["BOT_TOKEN"]).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("admin", admin))
app.add_handler(CommandHandler("login", login))
app.add_handler(CallbackQueryHandler(buttons))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, reply))
app.run_polling()
