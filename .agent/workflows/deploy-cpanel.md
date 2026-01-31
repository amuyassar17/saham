---
description: Deploy aplikasi Flask ke cPanel hosting
---

# Deploy ke cPanel Workflow

Workflow untuk deploy aplikasi stock trading ke cPanel hosting (DomaiNesia).

## Prerequisites Check

1. Pastikan Anda memiliki akses cPanel dengan Python support
2. Database sudah dibuat (PostgreSQL atau MySQL)
3. Domain/subdomain sudah di-setup

## Deployment Steps

### 1. Persiapan Database di cPanel

```bash
# Login ke cPanel → MySQL/PostgreSQL Databases
# Buat database baru: username_saham_trading
# Buat user baru dengan password kuat
# Grant ALL PRIVILEGES
```

Catat informasi database:
- Host: localhost
- Database: username_saham_trading
- User: username_sahamuser
- Password: [your-password]

### 2. Update Environment Variables

Edit file `.env` dengan informasi production:

```bash
FLASK_ENV=production
SECRET_KEY=[generate-random-key]
DATABASE_URL=postgresql://username_sahamuser:password@localhost:5432/username_saham_trading
DEBUG=False
```

Generate SECRET_KEY:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

### 3. Upload Files ke Server

**Option A: Via File Manager**
- Login cPanel → File Manager
- Navigate ke `public_html/`
- Buat folder `saham/`
- Upload semua file KECUALI: venv/, __pycache__/, .git/, instance/

**Option B: Via SSH + rsync**
```bash
rsync -avz --exclude 'venv' --exclude '__pycache__' --exclude '.git' \
  ./ username@yourdomain.com:~/public_html/saham/
```

### 4. Setup Python Application

Di cPanel:
1. Buka **Setup Python App**
2. Klik **CREATE APPLICATION**
3. Isi form:
   - Python version: 3.9
   - Application root: `/home/username/public_html/saham`
   - Application URL: saham.yourdomain.com
   - Application startup file: `passenger_wsgi.py`
   - Application entry point: `application`
4. Klik **CREATE**

### 5. Install Dependencies

// turbo
Via SSH:
```bash
ssh username@yourdomain.com
source ~/virtualenv/saham/3.9/bin/activate
cd ~/public_html/saham
pip install -r requirements.txt
```

Atau via cPanel Python App interface → Run Pip Install

### 6. Initialize Database

// turbo
```bash
source ~/virtualenv/saham/3.9/bin/activate
cd ~/public_html/saham
python setup_production_db.py
```

### 7. Update .htaccess

Edit `.htaccess` dan ganti `username` dengan username cPanel Anda:

```apache
PassengerEnabled On
PassengerAppRoot /home/username/public_html/saham
PassengerPython /home/username/virtualenv/saham/3.9/bin/python3
PassengerStartupFile passenger_wsgi.py
SetEnv FLASK_ENV production
```

### 8. Restart Application

// turbo
```bash
mkdir -p ~/public_html/saham/tmp
touch ~/public_html/saham/tmp/restart.txt
```

Atau via cPanel → Setup Python App → Restart

### 9. Verification

Test endpoints:
- Homepage: https://yourdomain.com/saham/
- API: https://yourdomain.com/saham/api/stocks
- Market Status: https://yourdomain.com/saham/api/market-status

Check logs jika ada error:
```bash
tail -f ~/public_html/saham/app.log
tail -f ~/logs/error_log
```

## Post-Deployment

### Setup Cron Jobs

Di cPanel → Cron Jobs, tambahkan:

```bash
# Fetch stock data setiap hari jam 16:30
30 16 * * 1-5 cd ~/public_html/saham && source ~/virtualenv/saham/3.9/bin/activate && python fetch_all_stocks.py
```

### Database Backup

Setup automatic backup atau manual:
```bash
pg_dump -U username_sahamuser username_saham_trading > backup_$(date +%Y%m%d).sql
```

## Troubleshooting

**Internal Server Error:**
- Check `.htaccess` path
- Check `.env` DATABASE_URL
- Check logs: `tail -f ~/logs/error_log`

**Module not found:**
```bash
source ~/virtualenv/saham/3.9/bin/activate
pip install [missing-module]
touch tmp/restart.txt
```

**Database connection error:**
- Verify credentials di `.env`
- Test: `python -c "from app import app, db; app.app_context().push(); db.engine.connect()"`

## Update Aplikasi

Untuk update setelah deployment:

```bash
ssh username@yourdomain.com
cd ~/public_html/saham
git pull origin main  # jika pakai git
source ~/virtualenv/saham/3.9/bin/activate
pip install -r requirements.txt
touch tmp/restart.txt
```

---

**Dokumentasi lengkap:** Lihat `DEPLOYMENT.md`
