import asyncio
import json
import os
import random
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

# --- AYARLAR ---
BOT_TOKEN = "8624607241:AAHmKMQ7Mjx8lj6dUioRz1GB1TGAcbCDb5E"
GRUP_ID = "@xfilearc" 
DB_FILE = "veriler.json"
PAYLASIM_ARALIGI = 1800  # 1800 saniye = 30 Dakika

# Paylaşım Modu: "SIRA" (baştan sona) veya "KARISIK" (rastgele)
MOD = "SIRA" 

FOTO, BASLIK, ACIKLAMA, LINK = range(4)

# --- VERİTABANI İŞLEMLERİ ---
def verileri_yukle():
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def verileri_kaydet(data):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)

# --- BUTON MENÜLERİ ---
def ana_menu_keyboard():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("⚡ Hızlı İçerik Ekle", callback_data="menu_ekle")],
        [InlineKeyboardButton("📋 İçerik Havuzu / Listele", callback_data="menu_liste")],
        [InlineKeyboardButton("📊 Bot Durumu", callback_data="menu_durum")]
    ])

# --- MENÜ & BAŞLANGIÇ ---
async def start_komut(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = "🚀 <b>Sonsuz Döngülü Paylaşım Paneli</b>\n\nİçerikler silinmez, sürekli döngüde paylaşılır."
    if update.message:
        await update.message.reply_text(text, parse_mode="HTML", reply_markup=ana_menu_keyboard())
    elif update.callback_query:
        await update.callback_query.message.edit_text(text, parse_mode="HTML", reply_markup=ana_menu_keyboard())

# --- ADIM ADIM İÇERİK EKLEME ---
async def ekle_baslat_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.message.reply_text("📸 <b>[1/4] Fotoğraf:</b> Görseli gönderin (/iptal):", parse_mode="HTML")
    return FOTO

async def ekle_baslat_komut(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("📸 <b>[1/4] Fotoğraf:</b> Görseli gönderin (/iptal):", parse_mode="HTML")
    return FOTO

async def foto_al(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['foto'] = update.message.photo[-1].file_id
    await update.message.reply_text("📌 <b>[2/4] Başlık:</b> Gönderi başlığını yazın:", parse_mode="HTML")
    return BASLIK

async def baslik_al(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['baslik'] = update.message.text
    await update.message.reply_text("📝 <b>[3/4] Açıklama:</b> Detaylı metni yazın:", parse_mode="HTML")
    return ACIKLAMA

async def aciklama_al(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data['aciklama'] = update.message.text
    await update.message.reply_text("🔗 <b>[4/4] Link:</b> Bağlantı adresini gönderin:", parse_mode="HTML")
    return LINK

async def link_al(update: Update, context: ContextTypes.DEFAULT_TYPE):
    link = update.message.text.strip()
    data = verileri_yukle()
    data.append({
        'foto': context.user_data['foto'],
        'baslik': context.user_data['baslik'],
        'aciklama': context.user_data['aciklama'],
        'link': link
    })
    verileri_kaydet(data)
    await update.message.reply_text("✅ <b>Eklendi!</b> Havuza dahil edildi, sürekli döngüde paylaşılacak.", parse_mode="HTML", reply_markup=ana_menu_keyboard())
    return ConversationHandler.END

async def iptal(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("❌ İşlem iptal edildi.", reply_markup=ana_menu_keyboard())
    return ConversationHandler.END

# --- BUTON TIKLAMA YÖNETİCİSİ ---
async def callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    data_code = query.data
    await query.answer()

    if data_code == "menu_ana":
        await start_komut(update, context)

    elif data_code == "menu_durum":
        data = verileri_yukle()
        txt = f"📊 <b>Bot Durumu</b>\n\n• Havuzdaki İçerik: <b>{len(data)} adet</b>\n• Paylaşım Aralığı: <b>{PAYLASIM_ARALIGI // 60} dk</b>\n• Mod: <b>Sonsuz Döngü ({MOD})</b>"
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Ana Menü", callback_data="menu_ana")]])
        await query.message.edit_text(txt, parse_mode="HTML", reply_markup=kb)

    elif data_code == "menu_liste":
        await paylasimlari_listele(query)

    elif data_code.startswith("sil_"):
        index = int(data_code.split("_")[1])
        data = verileri_yukle()
        if 0 <= index < len(data):
            data.pop(index)
            verileri_kaydet(data)
        await paylasimlari_listele(query)

async def paylasimlari_listele(query):
    data = verileri_yukle()
    if not data:
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("◀️ Ana Menü", callback_data="menu_ana")]])
        await query.message.edit_text("📭 Havuz boş! Henüz hiç içerik eklenmedi.", reply_markup=kb)
        return

    text = f"📋 <b>Döngüdeki İçerikler ({len(data)} Adet):</b>\nSilmek istediğiniz içeriğin butonuna basın:"
    buttons = []
    for i, item in enumerate(data[:10]):
        baslik_om = item.get('baslik', item['aciklama'])[:20]
        buttons.append([InlineKeyboardButton(f"🗑️ #{i+1}: {baslik_om}", callback_data=f"sil_{i}")])
    
    buttons.append([InlineKeyboardButton("◀️ Ana Menü", callback_data="menu_ana")])
    await query.message.edit_text(text, parse_mode="HTML", reply_markup=InlineKeyboardMarkup(buttons))

# --- YENİLENMİŞ SONSUZ DÖNGÜ PAYLAŞIM SİSTEMİ ---
async def paylasim_dongusu(app: Application):
    while True:
        try:
            data = verileri_yukle()
            if data:
                if MOD == "KARISIK" and len(data) > 1:
                    post = random.choice(data)
                else:
                    # Sıradaki ilk içeriği al
                    post = data.pop(0)
                    # İÇERİĞİ SİLMEDEN EN SONA TEKRAR EKLİYORUZ (SONSUZ DÖNGÜ)
                    data.append(post)
                    verileri_kaydet(data)

                caption_text = f"<b>{post.get('baslik', '')}</b>\n\n{post['aciklama']}"
                keyboard = [[InlineKeyboardButton("🔗 Bağlantıya Git", url=post['link'])]]

                await app.bot.send_photo(
                    chat_id=GRUP_ID,
                    photo=post['foto'],
                    caption=caption_text,
                    parse_mode="HTML",
                    reply_markup=InlineKeyboardMarkup(keyboard)
                )
                print("✅ Başarıyla paylaşıldı ve havuzun sonuna aktarıldı.")
            else:
                print("ℹ️ Havuz boş, içerik eklenmesi bekleniyor...")

        except Exception as e:
            print(f"⚠️ Paylaşım sırasında hata: {e}")

        # Her paylaşım sonrası belirlediğin süre kadar bekler (30 Dakika)
        await asyncio.sleep(PAYLASIM_ARALIGI)

async def post_init(app: Application):
    asyncio.create_task(paylasim_dongusu(app))

def main():
    app = Application.builder().token(BOT_TOKEN).post_init(post_init).build()

    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("ekle", ekle_baslat_komut),
            CallbackQueryHandler(ekle_baslat_callback, pattern="^menu_ekle$")
        ],
        states={
            FOTO: [MessageHandler(filters.PHOTO, foto_al)],
            BASLIK: [MessageHandler(filters.TEXT & ~filters.COMMAND, baslik_al)],
            ACIKLAMA: [MessageHandler(filters.TEXT & ~filters.COMMAND, aciklama_al)],
            LINK: [MessageHandler(filters.TEXT & ~filters.COMMAND, link_al)],
        },
        fallbacks=[CommandHandler("iptal", iptal)]
    )

    app.add_handler(CommandHandler("start", start_komut))
    app.add_handler(conv_handler)
    app.add_handler(CallbackQueryHandler(callback_handler))

    print("Sonsuz döngülü bot aktif...")
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()

