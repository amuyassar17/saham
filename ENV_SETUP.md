# 📝 Setup Environment Variables untuk Production

## File .env.production Sudah Dibuat! ✅

File `.env.production` sudah berisi konfigurasi lengkap dengan:

### ✅ Database Configuration
```
Host: localhost
Database: absenkic_saham
User: absenkic_sahamtrade
Password: saham@trade
Port: 5432
```

### ✅ Security
- `SECRET_KEY` sudah di-generate secara random
- `DEBUG=False` untuk production
- Session cookies secure

---

## 🚀 Cara Menggunakan

### Option 1: Rename untuk Development Lokal (Testing)

Jika ingin test di lokal dengan database production:

```bash
# Backup .env lama (jika ada)
mv .env .env.local.backup

# Gunakan .env.production
cp .env.production .env

# Test aplikasi
python3 app.py
```

### Option 2: Upload ke cPanel (Production)

Saat deploy ke cPanel:

1. **Upload `.env.production` ke server**
   ```bash
   # Via SCP/SFTP
   scp .env.production username@yourdomain.com:~/public_html/saham/.env
   ```

2. **Atau via File Manager cPanel:**
   - Upload file `.env.production`
   - Rename menjadi `.env`

3. **Set permissions:**
   ```bash
   chmod 600 ~/public_html/saham/.env
   ```

---

## ⚠️ PENTING - Password dengan Karakter Khusus

Database password Anda mengandung karakter `@` yang bisa menyebabkan masalah dalam URL.

**Jika ada error koneksi database**, gunakan URL encoding:

Edit `.env` dan ganti baris `DATABASE_URL` dengan:

```bash
# Ganti @ dalam password dengan %40
DATABASE_URL=postgresql://absenkic_sahamtrade:saham%40trade@localhost:5432/absenkic_saham
```

---

## 🔧 Test Database Connection

Setelah setup `.env`, test koneksi:

```bash
# Activate virtual environment (jika di cPanel)
source ~/virtualenv/saham/3.9/bin/activate

# Test connection
python3 -c "from app import app, db; app.app_context().push(); db.engine.connect(); print('✅ Database connection OK!')"
```

---

## 📋 Optional Configuration

Edit `.env` untuk mengaktifkan fitur tambahan:

### Telegram Notifications
```bash
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_CHAT_ID=your_chat_id
```

### Email (untuk verifikasi user)
```bash
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=your_email@gmail.com
MAIL_PASSWORD=your_app_password
```

### OpenAI Integration
```bash
OPENAI_API_KEY=sk-your-api-key
```

---

## 🔒 Security Checklist

- [x] `SECRET_KEY` adalah random string (sudah di-generate)
- [x] `DEBUG=False` di production
- [ ] File `.env` **TIDAK** di-commit ke Git (sudah ada di `.gitignore`)
- [ ] File permissions: `chmod 600 .env`
- [ ] Password database cukup kuat

---

## 📁 File Structure

```
saham/
├── .env.production     ← File ini (untuk production)
├── .env.example        ← Template/example
└── .env                ← Active config (rename dari .env.production)
```

---

## 🆘 Troubleshooting

### Error: "could not connect to server"
- Check database service running: `systemctl status postgresql`
- Verify database credentials
- Check firewall/port 5432

### Error: "password authentication failed"
- Verify username: `absenkic_sahamtrade`
- Verify password: `saham@trade`
- Try URL-encoded version: `saham%40trade`

### Error: "database does not exist"
- Create database: `createdb absenkic_saham`
- Or via psql: `CREATE DATABASE absenkic_saham;`

---

**Next Steps:**
1. ✅ File `.env.production` sudah siap
2. Upload ke cPanel atau rename untuk testing lokal
3. Test database connection
4. Lanjutkan dengan deployment (lihat `DEPLOYMENT.md`)
