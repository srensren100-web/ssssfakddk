#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ═══════════════════════════════════════════
# 🦁 بوت أسد بغداد — نسخة كاملة (فيديوهات)
# المطور: @Du_SAD
# ═══════════════════════════════════════════
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
import json, os, time, threading
from http.server import BaseHTTPRequestHandler, HTTPServer

# ═══════ الإعدادات ═══════
TOKEN = "8985784313:AAFVVuP9lrYcwiPchF9zvLO10pIU6uQ_8Eo" # غير التوكن هنا
ADMIN_ID = 6722680292
DEV_NAME = "أسد بغداد"
DEV_USER = "@Du_SAD"
PASSWORD = "كسم الدنيا"

# ═══════ مسار الحفظ (معدل للاستضافة) ═══════
BASE_DIR = "/tmp/video_bot_data"
os.makedirs(BASE_DIR, exist_ok=True)

# دالة لجلب مسار الملف (تقرأ من المجلد الحالي أولاً، إذا ماكو من /tmp)
def get_file_path(filename):
    if os.path.exists(filename):
        return filename
    tmp_path = os.path.join(BASE_DIR, filename)
    if os.path.exists(tmp_path):
        return tmp_path
    return tmp_path

USERS_FILE = get_file_path("users.json")
VIDEOS_FILE = get_file_path("videos.json")
AUTH_FILE = get_file_path("authed.json")
BANNED_FILE = get_file_path("banned.json")
ADMINS_FILE = get_file_path("admins.json")
NAMES_FILE = get_file_path("names.json")

bot = telebot.TeleBot(TOKEN, parse_mode="HTML")

# ═══════ keep_alive ═══════
def keep_alive():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Bot is alive")
        def log_message(self, *a): pass
    def run():
        try:
            HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
        except Exception as e:
            print("keep_alive:", e)
    threading.Thread(target=run, daemon=True).start()

# ═══════ JSON ═══════
def load_json(fn, default):
    if os.path.exists(fn):
        with open(fn, "r", encoding="utf-8") as f:
            try:
                c = f.read().strip()
                return json.loads(c) if c else default
            except: return default
    return default

def save_json(fn, data):
    with open(fn, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)

users = set(load_json(USERS_FILE, []))
videos = load_json(VIDEOS_FILE, {"banat": [], "hlween": []})
authed = set(load_json(AUTH_FILE, []))
banned = set(load_json(BANNED_FILE, []))
admins = set(load_json(ADMINS_FILE, []))
user_names = load_json(NAMES_FILE, {})

def save_users(): save_json(USERS_FILE, list(users))
def save_videos(): save_json(VIDEOS_FILE, videos)
def save_authed(): save_json(AUTH_FILE, list(authed))
def save_banned(): save_json(BANNED_FILE, list(banned))
def save_admins(): save_json(ADMINS_FILE, list(admins))
def save_names(): save_json(NAMES_FILE, user_names)

def is_auth(uid): return uid in authed
def is_admin(uid): return uid == ADMIN_ID or uid in admins
def is_dev(uid): return uid == ADMIN_ID

uploading_section = {}
send_index = {}
message_tracker = {}
waiting_password = {}

def logo_text():
    return "🦁✨ <b>أســد بـغــداد</b> ✨🦁"

# ═══════ أزرار ═══════
def kb_main(uid):
    kb = InlineKeyboardMarkup()
    kb.row(
        InlineKeyboardButton("👧 قسم البنات", callback_data="show_banat"),
        InlineKeyboardButton("🫦 قسم الحلوين", callback_data="show_hlween")
    )
    if is_dev(uid):
        kb.add(InlineKeyboardButton("⬆️ رفع فيديو", callback_data="upload"))
        kb.add(InlineKeyboardButton("📢 إذاعة", callback_data="broadcast"))
        kb.add(InlineKeyboardButton("👥 عدد المستخدمين", callback_data="users_count"))
        kb.add(InlineKeyboardButton("🧹 تنظيف المكرر", callback_data="clean_duplicates"))
        kb.add(InlineKeyboardButton("🚫 حظر مستخدم", callback_data="ban_menu"))
        kb.add(InlineKeyboardButton("✅ إزالة الحظر", callback_data="unban_menu"))
        kb.add(InlineKeyboardButton("🛡️ الأدمن", callback_data="admin_menu"))
    elif is_admin(uid):
        kb.add(InlineKeyboardButton("⬆️ رفع فيديو", callback_data="upload"))
    kb.add(InlineKeyboardButton("📩 مراسلة المطور", url="https://t.me/Du_SAD"))
    return kb

def kb_upload():
    kb = InlineKeyboardMarkup()
    kb.row(
        InlineKeyboardButton("👧 قسم البنات", callback_data="upload_banat"),
        InlineKeyboardButton("🫦 قسم الحلوين", callback_data="upload_hlween")
    )
    kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home"))
    return kb

def kb_after_upload():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home"))
    return kb

def kb_users_list(prefix, page=0, per_page=50):
    kb = InlineKeyboardMarkup()
    ulist = sorted([u for u in users if u != ADMIN_ID])
    total = len(ulist)
    start = page * per_page
    end = start + per_page
    page_users = ulist[start:end]
    for u in page_users:
        name = user_names.get(str(u), "مستخدم")[:25]
        kb.add(InlineKeyboardButton(f"👤 {name} | {u}", callback_data=f"{prefix}_{u}"))
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️ السابق", callback_data=f"{prefix}_page_{page-1}"))
    if end < total:
        nav.append(InlineKeyboardButton("➡️ التالي", callback_data=f"{prefix}_page_{page+1}"))
    if nav: kb.row(*nav)
    kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="admin_menu"))
    return kb

def kb_banned_list(page=0, per_page=50):
    kb = InlineKeyboardMarkup()
    blist = sorted(banned)
    total = len(blist)
    start = page * per_page
    end = start + per_page
    page_b = blist[start:end]
    for u in page_b:
        name = user_names.get(str(u), "مستخدم")[:25]
        kb.add(InlineKeyboardButton(f"✅ {name} | {u}", callback_data=f"unban_{u}"))
    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton("⬅️ السابق", callback_data=f"unban_page_{page-1}"))
    if end < total:
        nav.append(InlineKeyboardButton("➡️ التالي", callback_data=f"unban_page_{page+1}"))
    if nav: kb.row(*nav)
    kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="admin_menu"))
    return kb

def kb_admin_menu():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("➕ إضافة أدمن", callback_data="mkadmin_0"))
    kb.add(InlineKeyboardButton("🗑️ حذف أدمن", callback_data="rmadmin_0"))
    kb.add(InlineKeyboardButton("📋 قائمة الأدمن", callback_data="list_admins"))
    kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home"))
    return kb

# ═══════ /start ═══════
@bot.message_handler(commands=["start"])
def cmd_start(msg):
    uid = msg.chat.id
    if uid in banned:
        bot.send_message(uid, "🚫 <b>أنت محظور من هذا البوت</b>\n\nللاستفسار: @Du_SAD")
        return
    new_user = uid not in users
    users.add(uid); save_users()
    user_names[str(uid)] = msg.from_user.full_name
    save_names()

    if new_user and uid != ADMIN_ID:
        try:
            bot.send_message(ADMIN_ID,
                f"🔔 <b>جلاق جديد دخل البوت</b>\n"
                f"👤 {msg.from_user.full_name}\n"
                f"🆔 <code>{uid}</code>\n"
                f"📛 @{msg.from_user.username or '—'}\n"
                f"🕒 {time.strftime('%Y-%m-%d %H:%M')}")
        except: pass

    if is_auth(uid):
        show_main(uid)
    else:
        waiting_password[uid] = True
        bot.send_message(uid,
            f"{logo_text()}\n\n"
            f"🔐 <b>هذا البوت محمي بكلمة سر</b>\n\n"
            f"أرسل كلمة السر للمتابعة:")

def show_main(uid, edit_msg=None):
    text = (f"{logo_text()}\n\n"
            f"🖤 <b>نورت ابو العيوره💙</b>\n"
            f"اختر القسم الي يريحك 👇")
    if edit_msg:
        try:
            bot.edit_message_text(text, uid, edit_msg, reply_markup=kb_main(uid))
            return
        except: pass
    bot.send_message(uid, text, reply_markup=kb_main(uid))

@bot.message_handler(func=lambda m: m.chat.id in waiting_password, content_types=["text"])
def check_password(msg):
    uid = msg.chat.id
    if msg.text.strip() == PASSWORD:
        authed.add(uid); save_authed()
        waiting_password.pop(uid, None)
        bot.send_message(uid, "✅ <b>تم التحقق بنجاح!</b>\nمرحباً بك 👋")
        show_main(uid)
    else:
        bot.send_message(uid, "❌ <b>كلمة السر خاطئة</b>\nحاول مرة ثانية:")

# ═══════ عرض الفيديوهات ═══════
@bot.callback_query_handler(func=lambda c: c.data.startswith("show_"))
def show_videos(call):
    uid = call.message.chat.id
    if not is_auth(uid):
        bot.answer_callback_query(call.id, "🔐 أرسل كلمة السر", show_alert=True); return
    if uid in banned:
        bot.answer_callback_query(call.id, "🚫 أنت محظور", show_alert=True); return
    section = call.data.split("_")[1]
    vids = videos.get(section, [])
    if not vids:
        bot.answer_callback_query(call.id, "❌ لا توجد فيديوهات", show_alert=True); return
    send_index[uid] = {"section": section, "index": 0}
    message_tracker[uid] = []
    send_batch(uid)
    bot.answer_callback_query(call.id)

def send_batch(uid):
    data = send_index.get(uid)
    if not data: return
    section = data["section"]; index = data["index"]
    vids = videos.get(section, [])
    batch = vids[index:index+10]
    for mid in message_tracker.get(uid, []):
        try: bot.delete_message(uid, mid)
        except: pass
    message_tracker[uid] = []
    if not batch:
        bot.send_message(uid, "❌ لا توجد مقاطع."); return
    for i, vid in enumerate(batch, start=1):
        try:
            sent = bot.send_video(uid, vid, caption=f"🎬 مقطع رقم {index+i}")
            message_tracker[uid].append(sent.message_id)
            time.sleep(0.3)
        except: continue
    kb = InlineKeyboardMarkup()
    nav = []
    if index > 0:
        nav.append(InlineKeyboardButton("⬅️ السابق", callback_data="prev"))
    if index + 10 < len(vids):
        nav.append(InlineKeyboardButton("▶️ التالي", callback_data="next"))
    if nav: kb.row(*nav)
    kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="back_home"))
    info = bot.send_message(uid, f"✅ عرض {len(batch)} مقطع.", reply_markup=kb)
    message_tracker[uid].append(info.message_id)
    send_index[uid]["index"] += 10

@bot.callback_query_handler(func=lambda c: c.data == "next")
def cb_next(call):
    send_batch(call.message.chat.id); bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda c: c.data == "prev")
def cb_prev(call):
    uid = call.message.chat.id
    send_index[uid]["index"] = max(0, send_index[uid]["index"] - 20)
    send_batch(uid); bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda c: c.data == "back_home")
def cb_back(call):
    uid = call.message.chat.id
    for mid in message_tracker.get(uid, []):
        try: bot.delete_message(uid, mid)
        except: pass
    message_tracker[uid] = []
    send_index.pop(uid, None)
    try: bot.delete_message(uid, call.message.message_id)
    except: pass
    show_main(uid); bot.answer_callback_query(call.id)

# ═══════ رفع الفيديو ═══════
@bot.callback_query_handler(func=lambda c: c.data == "upload")
def cb_upload(call):
    uid = call.message.chat.id
    if not is_admin(uid):
        bot.answer_callback_query(call.id, "❌ للمطور فقط", show_alert=True); return
    bot.send_message(uid, "📁 اختر القسم:", reply_markup=kb_upload())
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("upload_"))
def cb_up_sec(call):
    uid = call.message.chat.id
    if not is_admin(uid): return
    section = call.data.split("_")[1]
    uploading_section[uid] = section
    name = "👧 البنات" if section == "banat" else "🫦 الحلوين"
    bot.send_message(uid, f"🎥 أرسل الفيديوهات لقسم {name}\n📊 العدد: {len(videos[section])}")
    bot.answer_callback_query(call.id)

@bot.message_handler(content_types=["video"])
def save_video(msg):
    uid = msg.chat.id
    if not is_admin(uid): return
    section = uploading_section.get(uid)
    if not section:
        bot.send_message(uid, "❗ اختر القسم أولاً."); return
    if msg.video.file_id not in videos[section]:
        videos[section].append(msg.video.file_id); save_videos()
        bot.send_message(uid,
            f"✅ <b>تم حفظ الفيديو</b>\n📁 القسم: {section}\n📊 العدد: {len(videos[section])}",
            reply_markup=kb_after_upload())
    else:
        bot.send_message(uid, "⚠️ الفيديو مكرر.")

# ═══════ الإحصائيات ═══════
@bot.callback_query_handler(func=lambda c: c.data == "users_count")
def cb_users_count(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    b = len(videos.get("banat", []))
    h = len(videos.get("hlween", []))
    bot.send_message(uid,
        f"📊 <b>الإحصائيات</b>\n\n"
        f"👥 الجلاقه: {len(users)}\n"
        f"👧 فيديوهات البنات: {b}\n"
        f"🫦 فيديوهات الحلوين: {h}\n"
        f"🎬 الإجمالي: {b+h}\n"
        f"🚫 المحظورين: {len(banned)}\n"
        f"🛡️ الأدمن: {len(admins)}")
    bot.answer_callback_query(call.id)

# ═══════ الإذاعة ═══════
@bot.callback_query_handler(func=lambda c: c.data == "broadcast")
def cb_broadcast(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    bot.send_message(uid, "✉️ أرسل الرسالة للإذاعة:")
    bot.register_next_step_handler(call.message, do_broadcast)
    bot.answer_callback_query(call.id)

def do_broadcast(msg):
    sent = 0
    for u in list(users):
        if u in banned: continue
        try:
            bot.copy_message(u, msg.chat.id, msg.message_id)
            sent += 1
            time.sleep(0.05)
        except: continue
    bot.send_message(ADMIN_ID, f"✅ تم الإرسال لـ {sent}/{len(users)}")

# ═══════ تنظيف المكرر ═══════
@bot.callback_query_handler(func=lambda c: c.data == "clean_duplicates")
def cb_clean(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    before = {k: len(videos[k]) for k in videos}
    for sec in videos:
        videos[sec] = list(dict.fromkeys(videos[sec]))
    save_videos()
    after = {k: len(videos[k]) for k in videos}
    lines = [f"🧹 {k}: حذف {before[k]-after[k]}" for k in videos]
    bot.send_message(uid, "✅ تم التنظيف:\n" + "\n".join(lines))
    bot.answer_callback_query(call.id)

# ═══════ 🚫 حظر مستخدم ═══════
@bot.callback_query_handler(func=lambda c: c.data == "ban_menu")
def cb_ban_menu(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    ulist = [u for u in users if u != ADMIN_ID]
    if not ulist:
        bot.answer_callback_query(call.id, "📭 لا يوجد مستخدمين", show_alert=True); return
    try:
        bot.edit_message_text(
            f"🚫 <b>اختر مستخدم للحظر</b>\n👥 العدد: {len(ulist)}",
            uid, call.message.message_id,
            reply_markup=kb_users_list("ban", 0))
    except:
        bot.send_message(uid, "🚫 اختر مستخدم:", reply_markup=kb_users_list("ban", 0))
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("ban_page_"))
def cb_ban_page(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    page = int(call.data.split("_")[-1])
    try:
        bot.edit_message_text("🚫 اختر مستخدم:", uid, call.message.message_id,
                              reply_markup=kb_users_list("ban", page))
    except: pass
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("ban_") and not c.data.startswith("ban_page_") and c.data != "ban_menu")
def cb_ban_confirm(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    target = int(call.data.split("_")[1])
    if target == ADMIN_ID:
        bot.answer_callback_query(call.id, "❌ ما تقدر تحظر المطور", show_alert=True); return
    name = user_names.get(str(target), "مستخدم")
    kb = InlineKeyboardMarkup()
    kb.row(
        InlineKeyboardButton("✅ خيولي", callback_data=f"banok_{target}"),
        InlineKeyboardButton("❌ خطية", callback_data=f"banno_{target}")
    )
    try:
        bot.edit_message_text(
            f"⚠️ <b>هل أنت متأكد من حظر هذا الجلاق؟</b>\n\n"
            f"👤 {name}\n🆔 <code>{target}</code>",
            uid, call.message.message_id, reply_markup=kb)
    except:
        bot.send_message(uid, f"⚠️ هل أنت متأكد من حظر {name}؟", reply_markup=kb)
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("banok_"))
def cb_do_ban(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    target = int(call.data.split("_")[1])
    banned.add(target); save_banned()
    name = user_names.get(str(target), "مستخدم")
    try:
        bot.edit_message_text(
            f"✅ <b>تم حظر الجلاق</b>\n\n"
            f"👤 {name}\n🆔 <code>{target}</code>",
            uid, call.message.message_id,
            reply_markup=InlineKeyboardMarkup().add(
                InlineKeyboardButton("🔙 رجوع", callback_data="admin_menu")))
    except:
        bot.send_message(uid, f"✅ تم حظر {name}")
    try:
        bot.send_message(target, "🚫 <b>تم حظرك من البوت يا كواد</b>")
    except: pass
    bot.answer_callback_query(call.id, "✅ تم الحظر")

@bot.callback_query_handler(func=lambda c: c.data.startswith("banno_"))
def cb_cancel_ban(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    try:
        bot.edit_message_text(
            "❌ <b>تم إلغاء الحظر</b>",
            uid, call.message.message_id,
            reply_markup=InlineKeyboardMarkup().add(
                InlineKeyboardButton("🔙 رجوع", callback_data="admin_menu")))
    except:
        bot.send_message(uid, "❌ تم الإلغاء")
    bot.answer_callback_query(call.id)

# ═══════ ✅ إزالة الحظر ═══════
@bot.callback_query_handler(func=lambda c: c.data == "unban_menu")
def cb_unban_menu(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    if not banned:
        bot.answer_callback_query(call.id, "📭 لا يوجد محظورين", show_alert=True); return
    try:
        bot.edit_message_text(
            f"✅ <b>اختر للإزالة</b>\n🚫 المحظورين: {len(banned)}",
            uid, call.message.message_id,
            reply_markup=kb_banned_list(0))
    except:
        bot.send_message(uid, "✅ اختر:", reply_markup=kb_banned_list(0))
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("unban_page_"))
def cb_unban_page(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    page = int(call.data.split("_")[-1])
    try:
        bot.edit_message_text("✅ اختر:", uid, call.message.message_id,
                              reply_markup=kb_banned_list(page))
    except: pass
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("unban_") and not c.data.startswith("unban_page_") and c.data != "unban_menu")
def cb_unban_confirm(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    target = int(call.data.split("_")[1])
    name = user_names.get(str(target), "مستخدم")
    kb = InlineKeyboardMarkup()
    kb.row(
        InlineKeyboardButton("❌ خيولي", callback_data=f"unbanno_{target}"),
        InlineKeyboardButton("✅ خطية", callback_data=f"unbanok_{target}")
    )
    try:
        bot.edit_message_text(
            f"⚠️ <b>هل أنت متأكد من إزالة حظر هذا الجلاق؟</b>\n\n"
            f"👤 {name}\n🆔 <code>{target}</code>",
            uid, call.message.message_id, reply_markup=kb)
    except:
        bot.send_message(uid, f"⚠️ هل أنت متأكد من إزالة حظر {name}؟", reply_markup=kb)
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("unbanno_"))
def cb_cancel_unban(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    try:
        bot.edit_message_text(
            "❌ <b>تم إلغاء الإزالة</b>",
            uid, call.message.message_id,
            reply_markup=InlineKeyboardMarkup().add(
                InlineKeyboardButton("🔙 رجوع", callback_data="admin_menu")))
    except:
        bot.send_message(uid, "❌ تم الإلغاء")
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("unbanok_"))
def cb_do_unban(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    target = int(call.data.split("_")[1])
    name = user_names.get(str(target), "مستخدم")
    if target in banned:
        banned.remove(target); save_banned()
        try:
            bot.edit_message_text(
                f"✅ <b>تم إزالة الحظر</b>\n\n"
                f"👤 {name}\n🆔 <code>{target}</code>",
                uid, call.message.message_id,
                reply_markup=InlineKeyboardMarkup().add(
                    InlineKeyboardButton("🔙 رجوع", callback_data="admin_menu")))
        except:
            bot.send_message(uid, f"✅ تم إزالة الحظر عن {name}")
        try:
            bot.send_message(target, "✅ <b>تم إزالة الحظر عنك</b>")
        except: pass
    bot.answer_callback_query(call.id, "✅")

# ═══════ 🛡️ الأدمن ═══════
@bot.callback_query_handler(func=lambda c: c.data == "admin_menu")
def cb_admin_menu(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    try:
        bot.edit_message_text(
            f"🛡️ <b>إدارة الأدمن</b>\n\n"
            f"👥 المستخدمين: {len([u for u in users if u != ADMIN_ID])}\n"
            f"🛡️ الأدمن الحاليين: {len(admins)}",
            uid, call.message.message_id,
            reply_markup=kb_admin_menu())
    except:
        bot.send_message(uid, "🛡️ إدارة الأدمن", reply_markup=kb_admin_menu())
    bot.answer_callback_query(call.id)

@bot.callback_query_handler(func=lambda c: c.data.startswith("mkadmin_"))
def cb_mkadmin(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    if call.data.startswith("mkadmin_page_"):
        page = int(call.data.split("_")[-1])
        try:
            bot.edit_message_text("➕ اختر مستخدم ليصير أدمن:", uid, call.message.message_id,
                                  reply_markup=kb_users_list("mkadmin", page))
        except: pass
        bot.answer_callback_query(call.id); return
    if call.data == "mkadmin_0":
        try:
            bot.edit_message_text("➕ اختر مستخدم:", uid, call.message.message_id,
                                  reply_markup=kb_users_list("mkadmin", 0))
        except:
            bot.send_message(uid, "➕ اختر:", reply_markup=kb_users_list("mkadmin", 0))
        bot.answer_callback_query(call.id); return
    target = int(call.data.split("_")[1])
    if target == ADMIN_ID:
        bot.answer_callback_query(call.id, "❌ هو المطور أصلاً", show_alert=True); return
    admins.add(target); save_admins()
    name = user_names.get(str(target), "مستخدم")
    try:
        bot.edit_message_text(
            f"✅ <b>تم إضافة أدمن</b>\n\n👤 {name}\n🆔 <code>{target}</code>",
            uid, call.message.message_id,
            reply_markup=InlineKeyboardMarkup().add(
                InlineKeyboardButton("🔙 رجوع", callback_data="admin_menu")))
    except:
        bot.send_message(uid, f"✅ تم إضافة {name} كأدمن")
    try:
        bot.send_message(target, "🛡️ <b>تم ترقيتك لأدمن!</b>\nأعد /start")
    except: pass
    bot.answer_callback_query(call.id, "✅")

@bot.callback_query_handler(func=lambda c: c.data.startswith("rmadmin_"))
def cb_rmadmin(call):
    uid = call.message.chat.id
    if not is_dev(uid): return
    if call.data.startswith("rmadmin_page_"):
        page = int(call.data.split("_")[-1])
        kb = InlineKeyboardMarkup()
        for a in sorted(admins):
            kb.add(InlineKeyboardButton(f"🗑️ {user_names.get(str(a),'مستخدم')} | {a}",
                                        callback_data=f"rmadmin_do_{a}"))
        kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="admin_menu"))
        try:
            bot.edit_message_text("🗑️ اختر أدمن للحذف:", uid, call.message.message_id, reply_markup=kb)
        except: pass
        bot.answer_callback_query(call.id); return
    if call.data == "rmadmin_0":
        if not admins:
            bot.answer_callback_query(call.id, "📭 لا يوجد أدمن", show_alert=True); return
        kb = InlineKeyboardMarkup()
        for a in sorted(admins):
            kb.add(InlineKeyboardButton(f"🗑️ {user_names.get(str(a),'مستخدم')} | {a}",
                                        callback_data=f"rmadmin_do_{a}"))
        kb.add(InlineKeyboardButton("🔙 رجوع", callback_data="admin_menu"))
        try:
            bot.edit_message_text("🗑️ اختر أدمن للحذف:", uid, call.message.message_id, reply_markup=kb)
        except:
            bot.send_message(uid, "🗑️ اختر:", reply_markup=kb)
        bot.answer_callback_query(call.id); return
    if call.data.startswith("rmadmin_do_"):
        target = int(call.data.split("_")[-1])
        if target in admins:
            admins.remove(target); save_admins()
            try:
                bot.edit_message_text(
                    f"✅ <b>تم حذف الأدمن</b>\n🆔 <code>{target}</code>",
                    uid, call.message.message_id,
                    reply_markup=InlineKeyboardMarkup().add(
                        InlineKeyboardButton("🔙 رجوع", callback_data="admin_menu")))
            except:
                bot.send_message(uid, f"✅ تم حذف {target}")
        bot.answer_callback_query(call.id, "✅")

@bot.callback_query_handler(func=lambda c: c.data == "list_admins")
def cb_list_admins(call)
    uid = call.message.chat.id
    if not is_dev(uid): return
    if not admins:
        txt = "📋 لا يوجد أدمن"
    else:
        txt = "📋 <b>الأدمن:</b>\n\n"
        for a in sorted(admins):
            txt += f"👤 {user_names.get(str(a),'مستخدم')}\n🆔 <code>{a}</code>\n\n"
    try:
        bot.edit_message_text(txt, uid, call.message.message_id,
                              reply_markup=InlineKeyboardMarkup().add(
                                  InlineKeyboardButton("🔙 رجوع", callback_data="admin_menu")))
    except:
        bot.send_message(uid, txt)
    bot.answer_callback_query(call.id)

# ═══════ التشغيل ═══════
if __name__ == "__main__":
    keep_alive()
    print(f"✅ البوت شغال — {DEV_NAME}")
    print(f"👑 {DEV_USER} (ID: {ADMIN_ID})")
    bot.infinity_polling(timeout=30, long_polling_timeout=30)
