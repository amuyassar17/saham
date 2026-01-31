# 🚀 Quick Start - Deploy ke cPanel

Panduan singkat untuk deploy Flask app ke cPanel DomaiNesia.

## 📦 Files yang Sudah Disiapkan

✅ `passenger_wsgi.py` - Entry point untuk cPanel
✅ `.htaccess` - Apache configuration
✅ `setup_production_db.py` - Database setup script
✅ `DEPLOYMENT.md` - Dokumentasi lengkap

## ⚡ Langkah Cepat

### 1️⃣ Buat Database di cPanel

```
cPanel → MySQL/PostgreSQL Databases
- Database: username_saham_trading
- User: username_sahamuser
- Password: [buat password kuat]
- Grant: ALL PRIVILEGES
```

### 2️⃣ Edit .env File

```bash
FLASK_ENV=production
SECRET_KEY=[generate dengan: python -c "import secrets; print(secrets.token_hex(32))"]
DATABASE_URL=postgresql://username_sahamuser:password@localhost:5432/username_saham_trading
DEBUG=False
```

### 3️⃣ Upload Files

Via File Manager atau FTP:
- Upload ke: `public_html/saham/`
- **Jangan upload:** venv/, __pycache__/, .git/, instance/

### 4️⃣ Setup Python App di cPanel

```
cPanel → Setup Python App → CREATE APPLICATION
- Python version: 3.9
- App root: /home/username/public_html/saham
- App URL: saham.yourdomain.com
- Startup file: passenger_wsgi.py
- Entry point: application
```

### 5️⃣ Edit .htaccess

Ganti `username` dengan username cPanel Anda:
```apache
PassengerPython /home/username/virtualenv/saham/3.9/bin/python3
PassengerAppRoot /home/username/public_html/saham
```

### 6️⃣ Install Dependencies (via SSH)

```bash
ssh username@yourdomain.com
source ~/virtualenv/saham/3.9/bin/activate
cd ~/public_html/saham
pip install -r requirements.txt
```

### 7️⃣ Setup Database

```bash
python setup_production_db.py
```

### 8️⃣ Restart App

```bash
touch tmp/restart.txt
```

### 9️⃣ Test!

Buka: `https://yourdomain.com/saham/`

---

## 🆘 Troubleshooting

**Error 500?**
```bash
tail -f ~/logs/error_log
tail -f ~/public_html/saham/app.log
```

**Module not found?**
```bash
source ~/virtualenv/saham/3.9/bin/activate
pip install [module-name]
touch tmp/restart.txt
```

**Database error?**
- Check `.env` DATABASE_URL
- Verify database credentials

---

## 📚 Dokumentasi Lengkap

Lihat **DEPLOYMENT.md** untuk panduan detail dan troubleshooting lengkap.

## 🔄 Update Aplikasi

```bash
cd ~/public_html/saham
git pull  # jika pakai git
source ~/virtualenv/saham/3.9/bin/activate
pip install -r requirements.txt
touch tmp/restart.txt
```

---

**Need help?** Baca `DEPLOYMENT.md` atau hubungi support DomaiNesia.
