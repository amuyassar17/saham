# 🚀 Panduan Deploy ke cPanel (DomaiNesia)

Panduan lengkap untuk deploy aplikasi Flask Stock Trading ke cPanel hosting DomaiNesia.

## 📋 Prerequisites

Sebelum mulai, pastikan Anda memiliki:

- ✅ Akses cPanel DomaiNesia
- ✅ Domain/subdomain yang sudah di-setup
- ✅ Akses SSH (optional, tapi sangat membantu)
- ✅ Database PostgreSQL atau MySQL

## 🗂️ Struktur Deployment

```
public_html/saham/          # Application root
├── passenger_wsgi.py       # Entry point (REQUIRED)
├── .htaccess              # Apache config
├── app.py                 # Flask application
├── config.py              # Configuration
├── models.py              # Database models
├── requirements.txt       # Dependencies
├── .env                   # Environment variables (IMPORTANT!)
├── data/                  # Data fetchers
├── analysis/              # Analysis modules
├── templates/             # HTML templates
├── static/                # CSS, JS, images
└── ...
```

---

## 📝 Langkah-Langkah Deployment

### Step 1: Persiapan Database

#### 1.1 Buat Database di cPanel

1. Login ke **cPanel**
2. Buka **MySQL® Databases** atau **PostgreSQL Databases**
3. Buat database baru:
   - Database name: `saham_trading` (atau nama lain)
   - User: Buat user baru dengan password kuat
   - Grant ALL PRIVILEGES ke user tersebut

4. **Catat informasi berikut:**
   ```
   Database Host: localhost (atau IP yang diberikan)
   Database Name: username_saham_trading
   Database User: username_sahamuser
   Database Password: [password yang dibuat]
   Database Port: 5432 (PostgreSQL) atau 3306 (MySQL)
   ```

#### 1.2 Jika Menggunakan MySQL (bukan PostgreSQL)

Edit `requirements.txt`, ganti:
```
psycopg2-binary>=2.9.9
```

Dengan:
```
PyMySQL>=1.0.0
```

Dan update `DATABASE_URL` format menjadi:
```
mysql+pymysql://user:password@localhost/dbname
```

---

### Step 2: Upload Files ke cPanel

#### Option A: Via File Manager (Mudah)

1. Login ke **cPanel**
2. Buka **File Manager**
3. Navigate ke `public_html/`
4. Buat folder baru: `saham`
5. Masuk ke folder `saham/`
6. Klik **Upload**
7. Upload semua file project KECUALI:
   - `venv/` (virtual environment - akan dibuat ulang)
   - `__pycache__/`
   - `.git/`
   - `instance/` (database lokal)

#### Option B: Via FTP (Lebih Cepat untuk File Banyak)

1. Download FTP client (FileZilla, Cyberduck, dll)
2. Connect dengan credentials dari cPanel
3. Upload semua file ke `public_html/saham/`

#### Option C: Via SSH + Git (Paling Efisien)

```bash
# SSH ke server
ssh username@yourdomain.com

# Navigate ke public_html
cd public_html

# Clone repository (jika menggunakan Git)
git clone https://github.com/yourusername/saham.git

# Atau upload via rsync
rsync -avz --exclude 'venv' --exclude '__pycache__' \
  /local/path/to/saham/ username@yourdomain.com:~/public_html/saham/
```

---

### Step 3: Setup Environment Variables

1. Di folder `saham/`, buat file `.env`
2. Copy dari `.env.example` dan edit:

```bash
# Production Environment Configuration

# Flask
FLASK_APP=app.py
FLASK_ENV=production
SECRET_KEY=generate-a-very-long-random-secret-key-here

# Database - UPDATE WITH YOUR CPANEL DATABASE INFO
DATABASE_URL=postgresql://username_sahamuser:password@localhost:5432/username_saham_trading

# Or for MySQL:
# DATABASE_URL=mysql+pymysql://username_sahamuser:password@localhost:3306/username_saham_trading

# Telegram (Optional - for notifications)
TELEGRAM_BOT_TOKEN=your_bot_token_here
TELEGRAM_CHAT_ID=your_chat_id_here

# API Keys (Optional)
OPENAI_API_KEY=your_openai_key_here

# Proxy Settings (Optional)
PROXY_ENABLED=False
PROXY_LIST_FILE=proxies.txt

# Security
DEBUG=False
TESTING=False
```

**⚠️ PENTING:**
- Ganti `username_` dengan username cPanel Anda
- Generate SECRET_KEY yang kuat (gunakan: `python -c "import secrets; print(secrets.token_hex(32))"`)
- **JANGAN** commit file `.env` ke Git!

---

### Step 4: Setup Python Application di cPanel

#### 4.1 Buka Setup Python App

1. Login ke **cPanel**
2. Cari dan buka **"Setup Python App"** atau **"Python"**
3. Klik **"CREATE APPLICATION"**

#### 4.2 Konfigurasi Application

Isi form dengan:

- **Python version:** `3.9` atau yang tersedia (minimal 3.8)
- **Application root:** `/home/username/public_html/saham`
- **Application URL:** Pilih domain/subdomain Anda
  - Contoh: `saham.yourdomain.com` atau `yourdomain.com/saham`
- **Application startup file:** `passenger_wsgi.py`
- **Application Entry point:** `application`

Klik **CREATE**

#### 4.3 Update .htaccess

Setelah aplikasi dibuat, cPanel akan generate `.htaccess`. Edit file tersebut dan pastikan ada:

```apache
PassengerEnabled On
PassengerAppRoot /home/username/public_html/saham
PassengerPython /home/username/virtualenv/saham/3.9/bin/python3
PassengerStartupFile passenger_wsgi.py
SetEnv FLASK_ENV production
```

**Ganti `username` dengan username cPanel Anda!**

---

### Step 5: Install Dependencies

#### Via cPanel Python App Interface

1. Di halaman **Setup Python App**, scroll ke bawah
2. Lihat bagian **"Configuration files"**
3. Klik **"Run Pip Install"** atau masukkan di terminal:

```bash
source /home/username/virtualenv/saham/3.9/bin/activate
cd /home/username/public_html/saham
pip install -r requirements.txt
```

#### Via SSH (Lebih Cepat)

```bash
# SSH ke server
ssh username@yourdomain.com

# Activate virtual environment
source ~/virtualenv/saham/3.9/bin/activate

# Navigate to app directory
cd ~/public_html/saham

# Install dependencies
pip install -r requirements.txt

# Verify installation
pip list
```

**Troubleshooting Dependencies:**

Jika ada error saat install, coba install satu per satu:
```bash
pip install flask flask-sqlalchemy flask-migrate
pip install pandas numpy yfinance ta
pip install psycopg2-binary  # atau PyMySQL untuk MySQL
pip install requests beautifulsoup4 lxml
pip install python-dotenv pytz
```

---

### Step 6: Initialize Database

#### Via SSH

```bash
# Activate virtual environment
source ~/virtualenv/saham/3.9/bin/activate
cd ~/public_html/saham

# Run database setup
python setup_production_db.py
```

#### Manual (jika SSH tidak tersedia)

1. Buka **cPanel → Terminal** (jika tersedia)
2. Atau gunakan Python script executor di cPanel
3. Run:

```python
from app import app, db
with app.app_context():
    db.create_all()
    print("Database tables created!")
```

---

### Step 7: Restart Application

#### Via cPanel

1. Buka **Setup Python App**
2. Klik aplikasi Anda
3. Klik **"Restart"** button

#### Via SSH

```bash
# Create/touch tmp/restart.txt to restart Passenger
mkdir -p ~/public_html/saham/tmp
touch ~/public_html/saham/tmp/restart.txt
```

---

### Step 8: Testing & Verification

#### 8.1 Akses Aplikasi

Buka browser dan akses:
- `https://yourdomain.com/saham` atau
- `https://saham.yourdomain.com`

#### 8.2 Check Endpoints

Test beberapa endpoint:

1. **Homepage:** `https://yourdomain.com/saham/`
2. **API Test:** `https://yourdomain.com/saham/api/stocks`
3. **Market Status:** `https://yourdomain.com/saham/api/market-status`

#### 8.3 Check Logs

Jika ada error, check logs:

**Via cPanel:**
- File Manager → `public_html/saham/`
- Lihat file: `app.log`, `flask_output.log`, `startup.log`

**Via SSH:**
```bash
tail -f ~/public_html/saham/app.log
tail -f ~/logs/error_log  # Apache error log
```

---

## 🔧 Troubleshooting

### Error: "Internal Server Error"

**Solusi:**
1. Check `.htaccess` - pastikan path benar
2. Check `.env` - pastikan DATABASE_URL benar
3. Check logs: `tail -f ~/logs/error_log`
4. Pastikan `passenger_wsgi.py` ada dan benar

### Error: "Module not found"

**Solusi:**
```bash
source ~/virtualenv/saham/3.9/bin/activate
cd ~/public_html/saham
pip install [missing-module]
touch tmp/restart.txt
```

### Database Connection Error

**Solusi:**
1. Verify database credentials di `.env`
2. Test koneksi:
```bash
python -c "from app import app, db; app.app_context().push(); db.engine.connect(); print('OK')"
```
3. Check database user privileges

### Static Files Not Loading

**Solusi:**
1. Check folder permissions: `chmod 755 static/`
2. Check `.htaccess` untuk static file handling
3. Verify path di templates: `{{ url_for('static', filename='...') }}`

### Application Slow / Timeout

**Solusi:**
1. Shared hosting memiliki resource limits
2. Optimize queries - add database indexes
3. Enable caching
4. Consider upgrade ke VPS jika traffic tinggi

---

## 🔒 Security Checklist

- [ ] `DEBUG=False` di `.env`
- [ ] `SECRET_KEY` adalah random string yang kuat
- [ ] `.env` file **TIDAK** di-commit ke Git
- [ ] Database password kuat
- [ ] HTTPS enabled (SSL certificate)
- [ ] File permissions benar (755 untuk folders, 644 untuk files)
- [ ] `.git/` folder di-exclude dari public access

---

## 🔄 Update Aplikasi

Untuk update aplikasi setelah deployment:

### Via Git (Recommended)

```bash
ssh username@yourdomain.com
cd ~/public_html/saham
git pull origin main
source ~/virtualenv/saham/3.9/bin/activate
pip install -r requirements.txt  # jika ada dependency baru
python -c "from app import app, db; app.app_context().push(); db.create_all()"  # jika ada model baru
touch tmp/restart.txt
```

### Via File Upload

1. Upload file yang diupdate via File Manager/FTP
2. Restart aplikasi: `touch tmp/restart.txt`

---

## 📊 Monitoring & Maintenance

### Cron Jobs untuk Background Tasks

Setup di **cPanel → Cron Jobs**:

```bash
# Fetch stock data setiap hari jam 16:30 (setelah market tutup)
30 16 * * 1-5 cd ~/public_html/saham && source ~/virtualenv/saham/3.9/bin/activate && python fetch_all_stocks.py

# Cleanup logs setiap minggu
0 0 * * 0 find ~/public_html/saham/*.log -mtime +7 -delete
```

### Database Backup

Setup automatic backup di cPanel atau manual:

```bash
# Backup database
pg_dump -U username_sahamuser username_saham_trading > backup_$(date +%Y%m%d).sql

# Restore
psql -U username_sahamuser username_saham_trading < backup_20260131.sql
```

---

## 🚀 Performance Tips

1. **Enable Caching:**
   - Add Flask-Caching
   - Cache API responses
   - Cache stock data

2. **Database Optimization:**
   - Add indexes pada kolom yang sering di-query
   - Use connection pooling

3. **CDN untuk Static Files:**
   - Upload CSS/JS ke CDN
   - Reduce server load

4. **Compress Responses:**
   - Enable gzip compression di Apache

---

## 📞 Support

Jika mengalami masalah:

1. **Check Logs:** Selalu check error logs terlebih dahulu
2. **DomaiNesia Support:** Hubungi support untuk masalah hosting
3. **Documentation:** Baca Flask dan Passenger documentation

---

## ⚠️ Limitations of Shared Hosting

**Perlu diketahui:**

- **Resource Limits:** CPU, Memory, dan execution time terbatas
- **No Background Workers:** Celery, RQ tidak bisa jalan
- **No WebSocket:** Real-time features terbatas
- **Shared IP:** Bisa kena rate limit dari external APIs

**Jika aplikasi berkembang, pertimbangkan:**
- VPS (DigitalOcean, Linode, Vultr)
- Cloud Platform (Railway, Render, Heroku)
- Dedicated Server

---

## ✅ Post-Deployment Checklist

- [ ] Aplikasi bisa diakses via browser
- [ ] Database connection berfungsi
- [ ] Login/Register berfungsi
- [ ] API endpoints merespons
- [ ] Stock data bisa di-fetch
- [ ] Static files (CSS/JS) ter-load
- [ ] Logs tidak ada error critical
- [ ] HTTPS enabled
- [ ] Backup strategy sudah di-setup
- [ ] Monitoring sudah aktif

---

**Selamat! Aplikasi Anda sudah live! 🎉**

Untuk pertanyaan atau bantuan lebih lanjut, silakan buka issue di repository atau hubungi support.
