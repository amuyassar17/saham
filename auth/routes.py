"""
Authentication Routes
"""
import secrets
from datetime import datetime, timedelta
from flask import render_template, redirect, url_for, flash, request, session, current_app
from flask_login import login_user, logout_user, login_required, current_user
from flask_mail import Message

from auth import auth_bp
from models import db, User, EmailToken


def generate_token():
    """Generate a secure random token"""
    return secrets.token_urlsafe(32)


def send_verification_email(user, token):
    """Send email verification link"""
    from app import mail
    
    verify_url = url_for('auth.verify_email', token=token, _external=True)
    
    msg = Message(
        subject='Verifikasi Email - IDX Trading System',
        recipients=[user.email],
        html=render_template('auth/email/verify.html', user=user, verify_url=verify_url),
    )
    
    try:
        mail.send(msg)
        return True
    except Exception as e:
        current_app.logger.error(f"Failed to send email: {e}")
        return False


def send_reset_email(user, token):
    """Send password reset link"""
    from app import mail
    
    reset_url = url_for('auth.reset_password', token=token, _external=True)
    
    msg = Message(
        subject='Reset Password - IDX Trading System',
        recipients=[user.email],
        html=render_template('auth/email/reset.html', user=user, reset_url=reset_url),
    )
    
    try:
        mail.send(msg)
        return True
    except Exception as e:
        current_app.logger.error(f"Failed to send email: {e}")
        return False


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = request.form.get('remember') == 'on'
        
        user = User.query.filter_by(email=email).first()
        
        if not user:
            flash('Email tidak terdaftar', 'error')
            return render_template('auth/login.html')
        
        if not user.check_password(password):
            flash('Password salah', 'error')
            return render_template('auth/login.html')
        
        if not user.is_verified:
            flash('Email belum diverifikasi. Silakan cek inbox Anda.', 'warning')
            return render_template('auth/login.html', show_resend_link=True, unverified_email=email)
        
        if not user.is_active:
            flash('Akun Anda dinonaktifkan. Hubungi admin.', 'error')
            return render_template('auth/login.html')
        
        # Login success
        user.last_login = datetime.utcnow()
        db.session.commit()
        login_user(user, remember=remember)
        
        next_page = request.args.get('next')
        return redirect(next_page or url_for('index'))
    
    return render_template('auth/login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Registration page"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        phone = request.form.get('phone', '').strip()
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        
        # Validation
        errors = []
        if not name or len(name) < 2:
            errors.append('Nama minimal 2 karakter')
        if not email or '@' not in email:
            errors.append('Email tidak valid')
        if len(password) < 8:
            errors.append('Password minimal 8 karakter')
        if password != confirm:
            errors.append('Konfirmasi password tidak cocok')
        
        # Check if email exists
        if User.query.filter_by(email=email).first():
            errors.append('Email sudah terdaftar')
        
        if errors:
            for error in errors:
                flash(error, 'error')
            return render_template('auth/register.html')
        
        # Create user
        user = User(
            name=name,
            email=email,
            phone=phone,
            is_verified=False,
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        # Create verification token
        token = generate_token()
        email_token = EmailToken(
            user_id=user.id,
            token=token,
            token_type='verify',
            expires_at=datetime.utcnow() + timedelta(hours=24),
        )
        db.session.add(email_token)
        db.session.commit()
        
        # Send verification email
        if send_verification_email(user, token):
            flash('Registrasi berhasil! Silakan cek email untuk verifikasi.', 'success')
        else:
            flash('Registrasi berhasil, tapi gagal mengirim email. Hubungi admin.', 'warning')
        
        # Check for pending donation from guest payment
        # This will be linked via email matching in webhook or manual process
        from models import Donation
        pending_donation = Donation.query.filter(
            Donation.user_id == None,
            Donation.message.like(f'%{email}%')
        ).first()
        
        if pending_donation and pending_donation.status == 'verified':
            # Link donation to user
            pending_donation.user_id = user.id
            
            # Upgrade to supporter if amount >= 100k
            if pending_donation.amount >= 100000:
                from datetime import timedelta
                user.tier = 'supporter'
                user.tier_expires_at = datetime.utcnow() + timedelta(days=30)
                user.total_donated = pending_donation.amount
                user.supporter_since = datetime.utcnow()
            
            db.session.commit()
            flash('Donasi Anda berhasil! Anda mendapat status Supporter.', 'success')
        
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html')


@auth_bp.route('/verify/<token>')
def verify_email(token):
    """Verify email with token"""
    email_token = EmailToken.query.filter_by(token=token, token_type='verify', is_used=False).first()
    
    if not email_token:
        flash('Link verifikasi tidak valid atau sudah digunakan', 'error')
        return redirect(url_for('auth.login'))
    
    if email_token.is_expired():
        flash('Link verifikasi sudah kadaluarsa. Silakan minta link baru.', 'error')
        return redirect(url_for('auth.login'))
    
    # Verify user
    user = email_token.user
    user.is_verified = True
    email_token.is_used = True
    db.session.commit()
    
    flash('Email berhasil diverifikasi! Silakan login.', 'success')
    return redirect(url_for('auth.login'))


@auth_bp.route('/resend-verification', methods=['POST'])
def resend_verification():
    """Resend verification email"""
    email = request.form.get('email', '').strip().lower()
    user = User.query.filter_by(email=email).first()
    
    if not user:
        flash('Email tidak terdaftar', 'error')
        return redirect(url_for('auth.login'))
    
    if user.is_verified:
        flash('Email sudah terverifikasi', 'info')
        return redirect(url_for('auth.login'))
    
    # Create new token
    token = generate_token()
    email_token = EmailToken(
        user_id=user.id,
        token=token,
        token_type='verify',
        expires_at=datetime.utcnow() + timedelta(hours=24),
    )
    db.session.add(email_token)
    db.session.commit()
    
    if send_verification_email(user, token):
        flash('Email verifikasi telah dikirim ulang', 'success')
    else:
        flash('Gagal mengirim email. Coba lagi nanti.', 'error')
    
    return redirect(url_for('auth.login'))


@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    """Request password reset"""
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        user = User.query.filter_by(email=email).first()
        
        if user:
            # Create reset token
            token = generate_token()
            email_token = EmailToken(
                user_id=user.id,
                token=token,
                token_type='reset',
                expires_at=datetime.utcnow() + timedelta(hours=1),
            )
            db.session.add(email_token)
            db.session.commit()
            
            send_reset_email(user, token)
        
        # Always show success (security - don't reveal if email exists)
        flash('Jika email terdaftar, link reset akan dikirim.', 'info')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/forgot_password.html')


@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """Reset password with token"""
    email_token = EmailToken.query.filter_by(token=token, token_type='reset', is_used=False).first()
    
    if not email_token or email_token.is_expired():
        flash('Link reset tidak valid atau sudah kadaluarsa', 'error')
        return redirect(url_for('auth.forgot_password'))
    
    if request.method == 'POST':
        password = request.form.get('password', '')
        confirm = request.form.get('confirm_password', '')
        
        if len(password) < 8:
            flash('Password minimal 8 karakter', 'error')
            return render_template('auth/reset_password.html', token=token)
        
        if password != confirm:
            flash('Konfirmasi password tidak cocok', 'error')
            return render_template('auth/reset_password.html', token=token)
        
        # Update password
        user = email_token.user
        user.set_password(password)
        email_token.is_used = True
        db.session.commit()
        
        flash('Password berhasil direset! Silakan login.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/reset_password.html', token=token)


@auth_bp.route('/logout')
@login_required
def logout():
    """Logout user"""
    logout_user()
    flash('Anda berhasil logout', 'info')
    return redirect(url_for('auth.login'))


# ========== Google OAuth ==========
@auth_bp.route('/google')
def google_login():
    """Initiate Google OAuth login"""
    from app import oauth
    redirect_uri = url_for('auth.google_callback', _external=True)
    return oauth.google.authorize_redirect(redirect_uri)


@auth_bp.route('/google/callback')
def google_callback():
    """Handle Google OAuth callback"""
    from app import oauth
    
    try:
        token = oauth.google.authorize_access_token()
        user_info = token.get('userinfo')
        
        if not user_info:
            flash('Gagal mendapatkan info dari Google', 'error')
            return redirect(url_for('auth.login'))
        
        email = user_info.get('email')
        name = user_info.get('name', email.split('@')[0])
        picture = user_info.get('picture')
        google_id = user_info.get('sub')
        
        # Check if user exists
        user = User.query.filter_by(email=email).first()
        
        if not user:
            # Create new user (auto-verified for OAuth)
            user = User(
                email=email,
                name=name,
                oauth_provider='google',
                oauth_id=google_id,
                avatar_url=picture,
                is_verified=True,
                is_active=True,
            )
            db.session.add(user)
            db.session.commit()
        else:
            # Update OAuth info and auto-verify
            if not user.oauth_provider:
                user.oauth_provider = 'google'
                user.oauth_id = google_id
            if picture:
                user.avatar_url = picture
            if not user.is_verified:
                user.is_verified = True
            db.session.commit()
        
        if not user.is_active:
            flash('Akun Anda dinonaktifkan. Hubungi admin.', 'error')
            return redirect(url_for('auth.login'))
        
        # Login
        user.last_login = datetime.utcnow()
        db.session.commit()
        login_user(user, remember=True)
        
        return redirect(url_for('index'))
        
    except Exception as e:
        current_app.logger.error(f"Google OAuth error: {e}")
        flash('Terjadi kesalahan saat login dengan Google', 'error')
        return redirect(url_for('auth.login'))
