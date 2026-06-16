import time
import re
import sqlite3
import threading
import random
import telebot
from telebot.types import ChatPermissions, InlineKeyboardMarkup, InlineKeyboardButton, ReactionTypeEmoji
from flask import Flask

app = Flask('')

@app.route('/')
def home():
    return "🔥 PREMIUM RIYA BOT IS ALIVE & FAST! 🔥"

def run_flask():
    app.run(host='0.0.0.0', port=8080)

# আপনার নতুন এপিআই টোকেন ও ওনার আইডি
API_TOKEN = '8750302387:AAGGm4aPhPUmVYwzsJLt4ZAHdBqCbJR-c6w'
OWNER_ID = 8033849812

bot = telebot.TeleBot(API_TOKEN)
active_groups = {}
user_warnings = {}

# রিঅ্যাকশনের জন্য ইমোজি লিস্ট
REACTION_EMOJIS = ["👍", "❤️", "🔥", "🥰", "😎", "⚡", "✨", "🎉", "🤝", "🤩"]

def init_db():
    conn = sqlite3.connect('profanity_db.db', timeout=30)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            status TEXT
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS profanity (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            word TEXT,
            UNIQUE(user_id, word)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS custom_words (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            word TEXT,
            UNIQUE(user_id, word)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS groups (
            chat_id INTEGER PRIMARY KEY,
            chat_name TEXT,
            added_by_id INTEGER,
            added_by_name TEXT,
            invite_link TEXT
        )
    ''')
    conn.commit()
    conn.close()

init_db()

def check_user_status(user_id):
    conn = sqlite3.connect('profanity_db.db', timeout=30)
    cursor = conn.cursor()
    cursor.execute('SELECT status FROM users WHERE user_id = ?', (user_id,))
    row = cursor.fetchone()
    conn.close()
    return row[0] if row else None

def set_user_status(user_id, username, status):
    conn = sqlite3.connect('profanity_db.db', timeout=30)
    cursor = conn.cursor()
    if username and username != "No_Username":
        cursor.execute('''
            INSERT INTO users (user_id, username, status) 
            VALUES (?, ?, ?) 
            ON CONFLICT(user_id) DO UPDATE SET status=?, username=?
        ''', (user_id, username, status, status, username))
    else:
        cursor.execute('''
            INSERT INTO users (user_id, username, status) 
            VALUES (?, ?, ?) 
            ON CONFLICT(user_id) DO UPDATE SET status=?
        ''', (user_id, "No_Username", status, status))
    conn.commit()
    conn.close()

def get_profanity_list(user_id):
    conn = sqlite3.connect('profanity_db.db', timeout=30)
    cursor = conn.cursor()
    cursor.execute('SELECT word FROM profanity WHERE user_id = ?', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return [row[0] for row in rows]

def get_custom_words_list(user_id):
    conn = sqlite3.connect('profanity_db.db', timeout=30)
    cursor = conn.cursor()
    cursor.execute('SELECT word FROM custom_words WHERE user_id = ?', (user_id,))
    rows = cursor.fetchall()
    conn.close()
    return [row[0] for row in rows]

def is_admin(chat_id, user_id):
    try:
        admins = bot.get_chat_administrators(chat_id)
        return any(admin.user.id == user_id for admin in admins)
    except Exception:
        return False

def delay_unmute(chat_id, user_id, delay):
    time.sleep(delay)
    try:
        bot.restrict_chat_member(
            chat_id, user_id, 
            permissions=ChatPermissions(
                can_send_messages=True, can_send_media_messages=True, 
                can_send_other_messages=True, can_add_web_page_previews=True
            )
        )
    except Exception:
        pass

def get_welcome_text(first_name):
    return (
        f"👋 <b>WELCOME, {first_name.upper()}!</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"✨ <b>RIYA PRO SECURITY BOT IS ONLINE</b> ✨\n\n"
        f"🤖 আমি একটি অত্যন্ত আধুনিক এবং স্টাইলিশ মাল্টি-ইউজার গ্রুপ প্রোটেকশন বট। "
        f"আপনার গ্রুপকে গালিগালাজ, Thrid-Party লিংক এবং স্প্যামারদের হাত থেকে রক্ষা করাই আমার কাজ।\n\n"
        f"📢 <b>নির্দেশনা:</b> বটের সম্পূর্ণ সেটআপ গাইড এবং সমস্ত মেম্বার ও অ্যাডমিন কমান্ডের কাজ বিস্তারিত জানতে "
        f"নিচের কমান্ডটি টাইপ করুন:\n"
        f"➡ /help"
    )

def get_help_text():
    return (
        "⚙️ <b>HELP & PREMIUM USER MANUAL (A TO Z)</b> ⚙️\n"
        "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        "🛡️ <b>বটের মূল কাজ:</b>\n"
        "আপনার গ্রুপ চ্যাটকে গালি, স্প্যাম এবং অবৈধ লিংক থেকে ২৪/৭ নিরাপদ রাখা।\n\n"
        "🚀 <b>বট অ্যাক্টিভেশন গাইড:</b>\n"
        "১. প্রথমে বটকে আপনার গ্রুপে অ্যাড করুন।\n"
        "২. গ্রুপ সেটিংস থেকে বটকে <b>ALL ADMIN PERMISSIONS</b> দিন।\n"
        "৩. গ্রুপ চ্যাটে এসে ওনার বা অনুমোদিত ইউজার টাইপ করুন: <code>/work</code>\n\n"
        "✍️ <b>কন্ট্রোল কমান্ডস (ইনবক্সে ব্যবহারের জন্য):</b>\n"
        "➕ <code>/addgali [শব্দ]</code> ➜ আপনার গ্রুপ ফিল্টারে নতুন গালি যোগ করুন।\n"
        "🗑️ <code>/delgali [শব্দ]</code> ➜ আপনার ফিল্টার থেকে গালি মুছে ফেলুন।\n"
        "📜 <code>/galilist</code> ➜ আপনার সেভ করা গালির সম্পূর্ণ তালিকা।\n"
        "➕ <code>/addword [শব্দ]</code> ➜ কাস্টম শব্দ যোগ (শুধু মেসেজ ডিলিট হবে, কোনো শাস্তি দেওয়া হবে না)।\n"
        "➖ <code>/delword [শব্দ]</code> ➜ কাস্টম ডিলিট শব্দ তালিকা থেকে রিমুভ।\n"
        "📑 <code>/wordlist</code> ➜ কাস্টম ডিলিট শব্দের তালিকা।\n\n"
        "👮‍♂️ <b>গ্রুপ অ্যাডমিন কমান্ডস (মেসেজে রিপ্লাই দিয়ে):</b>\n"
        "👢 <code>/kick</code> ➜ গ্রুপ থেকে মেম্বারকে সাময়িক বের করে দেওয়া।\n"
        "🚫 <code>/ban</code> ➜ মেম্বারকে গ্রুপ থেকে আজীবনের জন্য ব্যান করা।\n"
        "🤫 <code>/mute</code> ➜ মেম্বারকে চ্যাটে কথা বলা বন্ধ করে দেওয়া।\n"
        "🔊 <code>/unmute</code> ➜ মিউট মেম্বারকে পুনরায় কথা বলার সুযোগ দেওয়া।\n\n"
        "🔒 <b>গ্রুপ চ্যাট মোড কন্ট্রোল:</b>\n"
        "🧱 <code>/lock</code> ➜ পুরো গ্রুপ লক! (অ্যাডমিন ছাড়া কেউ মেসেজ দিতে পারবে না)।\n"
        "🔓 <code>/unlock</code> ➜ গ্রুপ লক ওপেন! (সবাই স্বাভাবিক চ্যাট করতে পারবে)।"
    )

@bot.message_handler(commands=['start'])
def handle_start(message):
    uid = message.from_user.id
    uname = message.from_user.username or "No_Username"
    fname = message.from_user.first_name

    if uid == OWNER_ID:
        bot.reply_to(message, get_welcome_text(fname), parse_mode="HTML")
        return

    status = check_user_status(uid)

    if status == 'approved':
        bot.reply_to(message, get_welcome_text(fname), parse_mode="HTML")
    elif status == 'pending':
        bot.reply_to(message, "⏳ <b>WAITING FOR APPROVAL!</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n⚠️ আপনি ইতিমধ্যে রিকোয়েস্ট পাঠিয়েছেন। অনুগ্রহ করে বটের ওনার আপনাকে এক্সেস দেওয়া পর্যন্ত অপেক্ষা করুন।", parse_mode="HTML")
    else:
        set_user_status(uid, uname, 'pending')
        bot.reply_to(message, "❌ <b>ACCESS DENIED!</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n⚠️ আপনার কাছে এই বটের প্রিমিয়াম এক্সেস নেই! আপনার রিকোয়েস্টটি ওনারের কাছে পাঠানো হয়েছে। ওনার পারমিশন দিলে আপনি বটটি ব্যবহার করতে পারবেন।", parse_mode="HTML")
        
        markup = InlineKeyboardMarkup()
        btn_acc = InlineKeyboardButton("✅ ACCEPT", callback_data=f"acc_{uid}")
        btn_rej = InlineKeyboardButton("❌ REJECT", callback_data=f"rej_{uid}")
        markup.row(btn_acc, btn_rej)
        
        owner_msg = (
            f"🔔 <b>NEW ACCESS REQUEST RECEIVED!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"👤 <b>NAME:</b> {fname}\n"
            f"🆔 <b>USER ID:</b> <code>{uid}</code>\n"
            f"🔗 <b>USERNAME:</b> @{uname}\n\n"
            f"⚙️ এই ইউজারকে বটের এক্সেস দিতে বা বাতিল করতে নিচের বাটন চাপুন:"
        )
        bot.send_message(OWNER_ID, owner_msg, parse_mode="HTML", reply_markup=markup)

@bot.message_handler(commands=['help'])
def handle_help(message):
    uid = message.from_user.id
    if uid != OWNER_ID and check_user_status(uid) != 'approved':
        return
    bot.reply_to(message, get_help_text(), parse_mode="HTML")
@bot.callback_query_handler(func=lambda call: call.data.startswith(('acc_', 'rej_')))
def handle_callback(call):
    # বাটন ক্লিক করা ইউজারের আইডি চেক (টেলিগ্রাম ওনার ভ্যালিডেশন ফিক্স)
    if call.from_user.id != OWNER_ID: 
        bot.answer_callback_query(call.id, "❌ আপনি এই বটের মেকার বা ওনার নন!", show_alert=True)
        return
        
    action, target_uid = call.data.split('_')
    target_uid = int(target_uid)

    if action == 'acc':
        # আগের ইউজারনেম ডাটাবেজ থেকে রিড করে ফিক্স রাখা
        conn = sqlite3.connect('profanity_db.db', timeout=30)
        cursor = conn.cursor()
        cursor.execute('SELECT username FROM users WHERE user_id = ?', (target_uid,))
        existing_user = cursor.fetchone()
        current_uname = existing_user[0] if existing_user else "No_Username"
        conn.close()

        set_user_status(target_uid, current_uname, 'approved')
        bot.answer_callback_query(call.id, "✅ এক্সেস অনুমোদন করা হয়েছে!")
        
        bot.edit_message_text(f"✅ <b>REQUEST APPROVED!</b>\n━━━━━━━━━━━━━━━━━━━━━\nইউজার ID (<code>{target_uid}</code>)-কে সফলভাবে প্রিমিয়াম এক্সেস দেওয়া হয়েছে।", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")
        
        suc_msg = (
            f"🎉 <b>CONGRATULATIONS! ACCESS GRANTED!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"মেকার আপনাকে বটের প্রিমিয়াম এক্সেস দিয়েছেন! আপনি এখন নিজের গ্রুপে বটটি ব্যবহার করতে পারবেন।\n\n"
            f"📖 বটের সেটআপ এবং কমাণ্ড জানতে লিখুন: /help"
        )
        try: bot.send_message(target_uid, suc_msg, parse_mode="HTML")
        except Exception: pass
        
    elif action == 'rej':
        set_user_status(target_uid, "No_Username", 'rejected')
        bot.answer_callback_query(call.id, "❌ রিকোয়েস্ট রিজেক্ট করা হয়েছে!")
        bot.edit_message_text(f"❌ <b>REQUEST REJECTED!</b>\n━━━━━━━━━━━━━━━━━━━━━\nইউজার ID (<code>{target_uid}</code>)-এর এক্সেস রিকোয়েস্ট রিজেক্ট করা হয়েছে।", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")
        
        rej_msg = (
            f"🚫 <b>ACCESS REQUEST REJECTED!</b>\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"দুঃখিত, ওনার এই মুহূর্তে আপনার এক্সেস রিকোয়েস্টটি বাতিল করেছেন।"
        )
        try: bot.send_message(target_uid, rej_msg, parse_mode="HTML")
        except Exception: pass

@bot.message_handler(commands=['user'])
def show_approved_users(message):
    if message.from_user.id != OWNER_ID: return
    conn = sqlite3.connect('profanity_db.db', timeout=30)
    cursor = conn.cursor()
    cursor.execute("SELECT user_id, username FROM users WHERE status='approved'")
    rows = cursor.fetchall()
    conn.close()
    
    if not rows:
        bot.reply_to(message, "📭 <b>APPROVED LIST EMPTY!</b>\nবর্তমানে অনুমোদিত কোনো প্রিমিয়াম ইউজার নেই।", parse_mode="HTML")
        return
        
    bot.send_message(message.chat.id, "👑 <b>PREMIUM APPROVED USERS:</b>\n━━━━━━━━━━━━━━━━━━━━━", parse_mode="HTML")
    for row in rows:
        markup = InlineKeyboardMarkup()
        markup.add(InlineKeyboardButton("🗑️ REMOVE ACCESS", callback_data=f"rem_{row[0]}"))
        uname_display = f"@{row[1]}" if row[1] != "No_Username" else "ইউজারনেম নেই/লুকানো"
        u_info = f"👤 <b>USER:</b> {uname_display}\n🆔 <b>USER ID:</b> <code>{row[0]}</code>"
        bot.send_message(message.chat.id, u_info, parse_mode="HTML", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('rem_'))
def remove_user_callback(call):
    if call.from_user.id != OWNER_ID: 
        bot.answer_callback_query(call.id, "❌ আপনি এই বটের মেকার বা ওনার নন!", show_alert=True)
        return
        
    target_uid = int(call.data.split('_')[1])
    set_user_status(target_uid, "No_Username", "rejected")
    bot.answer_callback_query(call.id, "🗑️ এক্সেস রিমুভ করা হয়েছে!")
    bot.edit_message_text(f"🗑️ <b>ACCESS CANCELLED!</b>\nইউজার <code>{target_uid}</code>-এর এক্সেস স্থায়ীভাবে বাতিল করা হয়েছে।", chat_id=call.message.chat.id, message_id=call.message.message_id, parse_mode="HTML")
    try:
        bot.send_message(target_uid, "⚠️ <b>ACCESS REVOKED!</b>\n━━━━━━━━━━━━━━━━━━━━━\n👑 ওনার আপনার বটের প্রিমিয়াম এক্সেস বাতিল করেছেন।", parse_mode="HTML")
    except Exception: pass

@bot.message_handler(commands=['group'])
def show_group_list(message):
    if message.from_user.id != OWNER_ID: return
    conn = sqlite3.connect('profanity_db.db', timeout=30)
    cursor = conn.cursor()
    cursor.execute("SELECT chat_name, added_by_name, invite_link FROM groups")
    rows = cursor.fetchall()
    conn.close()
    
    if not rows:
        bot.reply_to(message, "📭 <b>NO ACTIVE GROUPS!</b>\nবটটি এখনও কোনো গ্রুপে সক্রিয় করা হয়নি।", parse_mode="HTML")
        return
        
    g_list = "📋 <b>ACTIVATED GROUPS SYSTEM:</b>\n━━━━━━━━━━━━━━━━━━━━━\n"
    for row in rows:
        link = row[2] if row[2] else "লিংক পাওয়া যায়নি/বট অ্যাডমিন নয়"
        g_list += f"🧱 <b>GROUP NAME:</b> {row[0].upper()}\n👤 <b>ADDED BY:</b> @{row[1]}\n🔗 <b>LINK:</b> {link}\n\n"
    bot.reply_to(message, g_list, parse_mode="HTML")

@bot.message_handler(commands=['addgali'])
def add_new_gali(message):
    uid = message.from_user.id
    if uid != OWNER_ID and check_user_status(uid) != 'approved': return
    tp = message.text.split(maxsplit=1)
    if len(tp) < 2: return
    nw = tp[1].strip().lower()
    
    conn = sqlite3.connect('profanity_db.db', timeout=30)
    cursor = conn.cursor()
    cursor.execute('SELECT 1 FROM profanity WHERE user_id = ? AND word = ?', (uid, nw))
    exists = cursor.fetchone()
    
    if exists:
        bot.reply_to(message, f"ℹ️ <b>শব্দটি অলরেডি আপনার ডাটাবেজে সংরক্ষিত আছে।</b>", parse_mode="HTML")
    else:
        cursor.execute('INSERT INTO profanity (user_id, word) VALUES (?, ?)', (uid, nw))
        conn.commit()
        bot.reply_to(message, f"✅ <b>GALI ADDED!</b>\nআপনার নিজস্ব ব্ল্যাকলিস্টে সফলভাবে যুক্ত হয়েছে: <code>{nw.upper()}</code>", parse_mode="HTML")
    conn.close()

@bot.message_handler(commands=['delgali'])
def delete_gali(message):
    uid = message.from_user.id
    if uid != OWNER_ID and check_user_status(uid) != 'approved': return
    tp = message.text.split(maxsplit=1)
    if len(tp) < 2: return
    tw = tp[1].strip().lower()
    try:
        conn = sqlite3.connect('profanity_db.db', timeout=30)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM profanity WHERE user_id = ? AND word = ?', (uid, tw))
        ch = conn.total_changes
        conn.commit()
        conn.close()
        if ch > 0: bot.reply_to(message, f"🗑️ <b>GALI REMOVED!</b>\nআপনার ব্ল্যাকলিস্ট থেকে মুছে ফেলা হয়েছে: <code>{tw.upper()}</code>", parse_mode="HTML")
    except Exception: pass

@bot.message_handler(commands=['galilist'])
def show_gali_list(message):
    uid = message.from_user.id
    if uid != OWNER_ID and check_user_status(uid) != 'approved': return
    words = get_profanity_list(uid)
    if not words:
        bot.reply_to(message, "📭 <b>LIST EMPTY!</b>\nআপনার নিজস্ব তালিকায় কোনো গালি সেট করা নেই।")
        return
    lt = "<b>🤬 YOUR PERSONAL BLACKLISTED WORDS:</b>\n━━━━━━━━━━━━━━━━━━━━━\n"
    for i, w in enumerate(words, 1): lt += f"{i}️⃣ <code>{w.upper()}</code>\n"
    bot.reply_to(message, lt, parse_mode="HTML")

@bot.message_handler(commands=['addword'])
def add_custom_word(message):
    uid = message.from_user.id
    if uid != OWNER_ID and check_user_status(uid) != 'approved': return
    tp = message.text.split(maxsplit=1)
    if len(tp) < 2: return
    nw = tp[1].strip().lower()
    
    conn = sqlite3.connect('profanity_db.db', timeout=30)
    cursor = conn.cursor()
    cursor.execute('SELECT 1 FROM custom_words WHERE user_id = ? AND word = ?', (uid, nw))
    exists = cursor.fetchone()
    
    if exists:
        bot.reply_to(message, f"ℹ️ <b>শব্দটি অলরেডি আপনার অটো-ডিলিট তালিকায় সংরক্ষিত আছে।</b>", parse_mode="HTML")
    else:
        cursor.execute('INSERT INTO custom_words (user_id, word) VALUES (?, ?)', (uid, nw))
        conn.commit()
        bot.reply_to(message, f"📝 <b>WORD ADDED!</b>\nগ্রুপ চ্যাটে এই শব্দটি সফলভাবে যুক্ত হয়েছে (শুধুমাত্র ডিলিট হবে): <code>{nw.upper()}</code>", parse_mode="HTML")
    conn.close()

@bot.message_handler(commands=['delword'])
def delete_custom_word(message):
    uid = message.from_user.id
    if uid != OWNER_ID and check_user_status(uid) != 'approved': return
    tp = message.text.split(maxsplit=1)
    if len(tp) < 2: return
    tw = tp[1].strip().lower()
    try:
        conn = sqlite3.connect('profanity_db.db', timeout=30)
        cursor = conn.cursor()
        cursor.execute('DELETE FROM custom_words WHERE user_id = ? AND word = ?', (uid, tw))
        ch = conn.total_changes
        conn.commit()
        conn.close()
        if ch > 0: bot.reply_to(message, f"🗑️ <b>WORD REMOVED!</b>\nঅটো-ডিলিট শব্দের তালিকা থেকে মুছে ফেলা হয়েছে: <code>{tw.upper()}</code>", parse_mode="HTML")
    except Exception: pass

@bot.message_handler(commands=['wordlist'])
def show_custom_words_list(message):
    uid = message.from_user.id
    if uid != OWNER_ID and check_user_status(uid) != 'approved': return
    words = get_custom_words_list(uid)
    if not words: return
    lt = "<b>📝 YOUR AUTO-DELETE WORDS LIST:</b>\n━━━━━━━━━━━━━━━━━━━━━\n"
    for i, w in enumerate(words, 1): lt += f"{i}️⃣ <code>{w.upper()}</code>\n"
    bot.reply_to(message, lt, parse_mode="HTML")

@bot.message_handler(commands=['work'])
def activate_bot(message):
    if message.chat.type in ['group', 'supergroup']:
        chat_id = message.chat.id
        uid = message.from_user.id
        uname = message.from_user.username or "No_Username"
        
        if uid != OWNER_ID and check_user_status(uid) != 'approved': return
        
        try:
            inv_link = bot.export_chat_invite_link(chat_id)
        except Exception:
            inv_link = None
            
        conn = sqlite3.connect('profanity_db.db', timeout=30)
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO groups (chat_id, chat_name, added_by_id, added_by_name, invite_link)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET added_by_id=?, added_by_name=?, invite_link=?
        ''', (chat_id, message.chat.title, uid, uname, inv_link, uid, uname, inv_link))
        conn.commit()
        conn.close()
        
        active_groups[chat_id] = uid
        bot.reply_to(message, "🎯 <b>PREMIUM SYSTEM ACTIVATED!</b>\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n🛡️ <b>Riya Bot এখন এই গ্রুপে সম্পূর্ণ সক্রিয়!</b> সর্বপ্রকার স্প্যাম ও গালিগালাজ এবং মেম্বার মেসেজে অটো-রিঅ্যাকশন চালু হয়েছে।", parse_mode="HTML")

@bot.message_handler(content_types=[
    'new_chat_members', 'left_chat_member', 'new_chat_title', 'new_chat_photo',
    'delete_chat_photo', 'group_chat_created', 'supergroup_chat_created',
    'channel_chat_created', 'migrate_to_chat_id', 'migrate_from_chat_id',
    'pinned_message', 'voice_chat_started', 'voice_chat_ended', 
    'video_chat_started', 'video_chat_ended', 
    'video_chat_participants_invited', 'video_chat_scheduled',
    'message_auto_delete_timer_changed', 'forum_topic_created', 
    'forum_topic_closed', 'forum_topic_reopened', 'forum_topic_edited',
    'general_forum_topic_hidden', 'general_forum_topic_unhidden',
    'write_access_allowed', 'user_shared', 'chat_shared'
])
def delete_system_messages(message):
    conn = sqlite3.connect('profanity_db.db', timeout=30)
    cursor = conn.cursor()
    cursor.execute('SELECT 1 FROM groups WHERE chat_id = ?', (message.chat.id,))
    active = cursor.fetchone()
    conn.close()
    
    if active:
        try: bot.delete_message(message.chat.id, message.message_id)
        except Exception: pass

@bot.message_handler(commands=['kick', 'ban', 'mute', 'unmute'])
def admin_actions(message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    if not is_admin(chat_id, user_id) and user_id != OWNER_ID: return
    if not message.reply_to_message: return
    tu = message.reply_to_message.from_user
    cmd = message.text.split()[0].lower()
    try:
        if '/kick' in cmd:
            bot.ban_chat_member(chat_id, tu.id)
            bot.unban_chat_member(chat_id, tu.id)
            bot.send_message(chat_id, f"👢 <b>ADMIN ACTION: KICKED OUT!</b>\n━━━━━━━━━━━━━━━━━━━━━\n👤 মেম্বার <b>{tu.first_name.upper()}</b> কে গ্রুপ থেকে কিক দেওয়া হয়েছে।", parse_mode="HTML")
        elif '/ban' in cmd:
            bot.ban_chat_member(chat_id, tu.id)
            bot.send_message(chat_id, f"🚫 <b>ADMIN ACTION: PERMANENT BAN!</b>\n━━━━━━━━━━━━━━━━━━━━━\n👤 মেম্বার <b>{tu.first_name.upper()}</b> কে গ্রুপ থেকে চিরতরে ব্যান করা হয়েছে।", parse_mode="HTML")
        elif '/mute' in cmd:
            bot.restrict_chat_member(chat_id, tu.id, permissions=ChatPermissions(can_send_messages=False))
            bot.send_message(chat_id, f"🤫 <b>ADMIN ACTION: MUTED!</b>\n━━━━━━━━━━━━━━━━━━━━━\n👤 মেম্বার <b>{tu.first_name.upper()}</b> এর গ্রুপ চ্যাট রাইটস বন্ধ করা হয়েছে।", parse_mode="HTML")
        elif '/unmute' in cmd:
            bot.restrict_chat_member(chat_id, tu.id, permissions=ChatPermissions(can_send_messages=True, can_send_media_messages=True, can_send_other_messages=True, can_add_web_page_previews=True))
            bot.send_message(chat_id, f"🔊 <b>ADMIN ACTION: UNMUTED!</b>\n━━━━━━━━━━━━━━━━━━━━━\n👤 মেম্বার <b>{tu.first_name.upper()}</b> এর ওপর থেকে মিউট তুলে নেওয়া হয়েছে।", parse_mode="HTML")
    except Exception: pass

@bot.message_handler(commands=['lock', 'unlock'])
def lock_group(message):
    chat_id = message.chat.id
    if not is_admin(chat_id, message.from_user.id) and message.from_user.id != OWNER_ID: return
    if '/lock' in message.text:
        bot.set_chat_permissions(chat_id, ChatPermissions(can_send_messages=False))
        bot.send_message(chat_id, "🔒 <b>PREMIUM SYSTEM: GROUP LOCKED!</b>\n━━━━━━━━━━━━━━━━━━━━━\n👮‍♂️ অ্যাডমিন ব্যতীত অন্য সব সাধারণ সদস্যদের মেসেজ পাঠানো বন্ধ করা হয়েছে।", parse_mode="HTML")
    else:
        bot.set_chat_permissions(chat_id, ChatPermissions(can_send_messages=True, can_send_media_messages=True, can_send_other_messages=True, can_add_web_page_previews=True))
        bot.send_message(chat_id, "🔓 <b>PREMIUM SYSTEM: GROUP UNLOCKED!</b>\n━━━━━━━━━━━━━━━━━━━━━\n🎉 গ্রুপের লক তুলে নেওয়া হয়েছে! এখন সবাই চ্যাট করতে পারবেন।", parse_mode="HTML")

@bot.message_handler(func=lambda message: True)
def handle_messages(message):
    chat_id = message.chat.id
    user_id = message.from_user.id
    if message.chat.type == 'private': return
    
    conn = sqlite3.connect('profanity_db.db', timeout=30)
    cursor = conn.cursor()
    cursor.execute('SELECT added_by_id FROM groups WHERE chat_id = ?', (chat_id,))
    row = cursor.fetchone()
    conn.close()
    
    if not row: return 
    manager_id = row[0] 

    # নন-অ্যাডমিনদের জন্য স্ল্যাশ (/) কমান্ড ব্লক
    text = message.text.strip() if message.text else ""
    if text.startswith('/'):
        if not is_admin(chat_id, user_id) and user_id != OWNER_ID:
            try: bot.delete_message(chat_id, message.message_id)
            except Exception: pass
            return

    # সাধারণ মেম্বারদের নরমাল মেসেজে অটো ইমোজি রিঅ্যাকশন ফিচার
    if not is_admin(chat_id, user_id) and user_id != OWNER_ID:
        try:
            chosen_emoji = random.choice(REACTION_EMOJIS)
            bot.set_message_reaction(chat_id, message.message_id, [ReactionTypeEmoji(chosen_emoji)], is_big=False)
        except Exception:
            pass

    if is_admin(chat_id, user_id) or user_id == OWNER_ID: return
    
    um = f'<a href="tg://user?id={user_id}">{message.from_user.first_name.upper()}</a>'
    text_lower = text.lower()

    # লিংক প্রোটেকশন
    if any(x in text_lower for x in ["http://", "https://", ".com", "t.me/", "wa.me"]):
        try:
            bot.delete_message(chat_id, message.message_id)
            bot.restrict_chat_member(chat_id, user_id, until_date=int(time.time()+1800), permissions=ChatPermissions(can_send_messages=False))
            bot.send_message(chat_id, f"🚨 <b>ILLEGAL LINK DETECTED!</b> 🚨\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n👤 <b>USER:</b> {um}\n🚫 <b>CRIME:</b> গ্রুপে থার্ড-পার্টি লিংক বা প্রোমোশন শেয়ার করা।\n⏳ <b>PUNISHMENT:</b> আপনাকে <b>৩০ মিনিটের জন্য মিউট</b> করা হলো!", parse_mode="HTML")
        except Exception: pass
        return

    # ম্যানেজার কাস্টম ডিলিট শব্দ চেকার
    if any((re.search(r'\b'+re.escape(w)+r'\b', text_lower) or w in text_lower) for w in get_custom_words_list(manager_id)):
        try: bot.delete_message(chat_id, message.message_id)
        except Exception: pass
        return

    # ম্যানেজার গালি চেকার
    if any((re.search(r'\b'+re.escape(w)+r'\b', text_lower) or w in text_lower) for w in get_profanity_list(manager_id)):
        try:
            bot.delete_message(chat_id, message.message_id)
            bot.restrict_chat_member(chat_id, user_id, permissions=ChatPermissions(can_send_messages=False))
            threading.Thread(target=delay_unmute, args=(chat_id, user_id, 10)).start()
            
            warn = user_warnings.get(user_id, 0) + 1
            user_warnings[user_id] = warn
            
            if warn == 1:
                bot.send_message(chat_id, f"🔞 <b>PROFANITY DETECTED | WARNING #1</b> 🔞\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n👤 <b>USER:</b> {um}\n🤬 <b>CRIME:</b> গ্রুপ চ্যাটে অশালীন ভাষা বা গালি ব্যবহার।\n⏳ <b>PUNISHMENT:</b> ১০ সেকেন্ডের জন্য আপনার মেসেজ লক করা হয়েছে।", parse_mode="HTML")
            elif warn == 2:
                bot.send_message(chat_id, f"🔞 <b>PROFANITY DETECTED | WARNING #2</b> 🔞\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n👤 <b>USER:</b> {um}\n🤬 <b>CRIME:</b> পুনরায় চ্যাটে অশালীন গালিগালাজ করা।\n⏳ <b>PUNISHMENT:</b> ১০ সেকেন্ডের জন্য মেসেজ লক।\n\n⚠️ <b>LAST CHANCE:</b> এটি আপনার শেষ সুযোগ! এরপর গালি দিলে গ্রুপ থেকে পার্মানেন্ট ব্যান করা হবে!", parse_mode="HTML")
            elif warn >= 3:
                bot.ban_chat_member(chat_id, user_id)
                bot.send_message(chat_id, f"🚫 <b>USER PERMANENTLY BANNED!</b> 🚫\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n👤 <b>USER:</b> {um}\n❌ <b>CRIME:</b> একাধিকবার ওয়ার্নিং দেওয়ার পরেও অনবরত গালিগালাজ করা।\n🔨 <b>ACTION:</b> আপনাকে গ্রুপ থেকে <b>চিরতরে ব্যান (BLACKLISTED)</b> করা হলো!", parse_mode="HTML")
                user_warnings[user_id] = 0
        except Exception: pass

if __name__ == '__main__':
    threading.Thread(target=run_flask, daemon=True).start()
    print("বট এবং Flask সার্ভার সফলভাবে চালু হয়েছে...")
    bot.infinity_polling()
