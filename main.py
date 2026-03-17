import os, sqlite3, requests, json
from flask import Flask
from threading import Thread
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

# --- SERVER CONSTANTS ---
app = Flask(__name__)
@app.route('/')
def home(): return "z.ween2x System is Live!"

def run():
    port = int(os.environ.get("PORT", 8080))
    app.run(host='0.0.0.0', port=port)

# --- CONFIG ---
TOKEN = "8155338241:AAH2Wt__0vFRvVdp1S-5IucgsWL3gNPJeZ0"
API_KEY = "1b43308f-7926-4ebd-a313-792d6e3c5005"
ADMIN_ID = 7155006319 
UPI_ID = "8120238780@ybl"

# --- DB & LOGIC ---
def init_db():
    conn = sqlite3.connect('zween2x_v2.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users 
                 (user_id TEXT, fee TEXT, match_id TEXT, team TEXT, captain TEXT, vc TEXT, backup TEXT, utr TEXT, status TEXT)''')
    conn.commit()
    conn.close()

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    init_db()
    msg = "🏆 **z.ween2x - mad by chouhan**\n\nApna Contest chunein:"
    kb = [[InlineKeyboardButton(f"💰 ₹{f}", callback_data=f"fee_{f}")] for f in [49, 99, 149]]
    await update.message.reply_text(msg, reply_markup=InlineKeyboardMarkup(kb), parse_mode='Markdown')

async def handle_clicks(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    data = q.data
    user_id = str(q.from_user.id)

    # 1. Fee Selection
    if data.startswith('fee_'):
        context.user_data['fee'] = data.split('_')[1]
        url = f"https://api.cricketdata.org/v1/currentMatches?apikey={API_KEY}"
        matches = requests.get(url).json().get('data', [])
        btns = [[InlineKeyboardButton(m['name'], callback_data=f"match_{m['id']}")] for m in matches[:5]]
        await q.edit_message_text("🏏 Duniya ke top 5 Matches (Live):", reply_markup=InlineKeyboardMarkup(btns))

    # 2. Match & Player Selection (Simulated 22 Players)
    elif data.startswith('match_'):
        context.user_data['match_id'] = data.split('_')[1]
        context.user_data['selected_players'] = []
        # Simulation: In real case, we fetch players from API
        players = ["Player " + str(i) for i in range(1, 23)] 
        btns = [[InlineKeyboardButton(p, callback_data=f"p_{p}")] for p in players]
        await q.edit_message_text("👥 Match ke 22 Khiladiyon mein se apne 11 Chunnein (Click karke select karein):", reply_markup=InlineKeyboardMarkup(btns))

    # 3. Player Selection Logic
    elif data.startswith('p_'):
        player = data.split('_')[1]
        selected = context.user_data.get('selected_players', [])
        if player not in selected and len(selected) < 11:
            selected.append(player)
            context.user_data['selected_players'] = selected
            await q.answer(f"{len(selected)}/11 Selected")
            if len(selected) == 11:
                # Ask for C/VC
                btns = [[InlineKeyboardButton(p, callback_data=f"cvc_{p}")] for p in selected]
                await q.edit_message_text("⭐ Ab Captain (C) aur Vice-Captain (VC) chunein:", reply_markup=InlineKeyboardMarkup(btns))

    # 4. Final Confirmation & Payment
    elif data.startswith('cvc_'):
        # Selection Logic for C/VC and Backup (Simplified for Bot UI)
        fee = context.user_data.get('fee')
        await q.edit_message_text(f"✅ Team Ready! (11 Players + 4 Backup)\n\n"
                                  f"💸 Entry Fee: ₹{fee}\n"
                                  f"🏦 UPI: `{UPI_ID}`\n\n"
                                  f"Payment karke UTR bhejien.", 
                                  parse_mode='Markdown')
        context.user_data['awaiting_utr'] = True

async def handle_utr(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if context.user_data.get('awaiting_utr'):
        utr = update.message.text
        fee = context.user_data.get('fee')
        # Admin Notification
        admin_msg = f"📩 **New Payment!**\nUser: {update.effective_user.id}\nFee: ₹{fee}\nUTR: `{utr}`\n\n/confirm_{update.effective_user.id} - Verify karne ke liye click karein."
        await context.bot.send_message(ADMIN_ID, admin_msg, parse_mode='Markdown')
        await update.message.reply_text("⏳ Admin verify kar raha hai. Success hone par aapko receipt mil jayegi.")
        context.user_data['awaiting_utr'] = False

def main():
    Thread(target=run).start()
    bot = Application.builder().token(TOKEN).build()
    bot.add_handler(CommandHandler("start", start))
    bot.add_handler(CallbackQueryHandler(handle_clicks))
    bot.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_utr))
    bot.run_polling()

if __name__ == '__main__': main()
