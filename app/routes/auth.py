import email
import random
import jwt
from datetime import datetime, timedelta

from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, session
from flask_login import login_user, logout_user, current_user, login_required
from flask_mail import Message

from app import mail, db
from app.models.user import User

auth_bp = Blueprint('auth', __name__)

def generate_otp():
    return str(random.randint(100000, 999999))

def role_required(*roles):
    """Decorator to enforce role-based access control."""
    def decorator(f):
        from functools import wraps
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('auth.login'))
            if current_user.role not in roles:
                flash("Unauthorized access. You do not have permissions for this page.", "danger")
                # Redirect based on user's actual role
                if current_user.role == 'patient':
                    return redirect(url_for('patient.dashboard'))
                elif current_user.role == 'doctor':
                    return redirect(url_for('doctor.dashboard'))
                elif current_user.role == 'lab':
                    return redirect(url_for('lab.dashboard'))
                elif current_user.role == 'pharmacy':
                    return redirect(url_for('pharmacy.dashboard'))
                elif current_user.role in ['admin', 'super_admin']:
                    return redirect(url_for('admin.dashboard'))
                return redirect(url_for('auth.login'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role', 'patient')
        
        # Validation
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email address already registered.', 'danger')
            return render_template('auth/register.html')
            
        new_user = User(
            name=name,
            email=email,
            role=role,
            is_verified=False
        )
        new_user.set_password(password)
        
        # Generate OTP
        otp = generate_otp()
        new_user.otp_code = otp
        new_user.otp_expiry = datetime.utcnow() + timedelta(minutes=10)
        
        db.session.add(new_user)
        db.session.commit()
        
        # Log the OTP for testing purposes since we don't have SMTP
        print(f"\n========================================")
        print(f"[OTP SYSTEM] Generated verification code for {email}: {otp}")
        print(f"========================================\n")
        msg = Message(
            subject="AI Doctor Verification OTP",
            recipients=[email]
        )

        msg.body = f"""
        Hello {name},

        Your verification OTP is:

        {otp}

        This OTP is valid for 10 minutes.
        """

        try:
            mail.send(msg)
            print("✅ OTP mail sent successfully")
        except Exception as e:
            print("❌ MAIL ERROR:", e)
        session['verify_email'] = email
        flash('Registration successful! Please check your email for the OTP verification code.', 'success')
        return redirect(url_for('auth.verify_otp'))
        
    return render_template('auth/register.html')

@auth_bp.route('/verify-otp', methods=['GET', 'POST'])
def verify_otp():
    email = session.get('verify_email')
    if not email:
        flash('Session expired. Please register again.', 'danger')
        return redirect(url_for('auth.register'))
        
    if request.method == 'POST':
        otp_input = request.form.get('otp')
        user = User.query.filter_by(email=email).first()
        
        if not user:
            flash('User not found.', 'danger')
            return redirect(url_for('auth.register'))
            
        if user.otp_code == otp_input and user.otp_expiry > datetime.utcnow():
            user.is_verified = True
            user.otp_code = None
            user.otp_expiry = None
            db.session.commit()
            
            session.pop('verify_email', None)
            flash('Email verified successfully! You can now log in.', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash('Invalid or expired OTP. Please check your console log and try again.', 'danger')
            
    return render_template('auth/verify_otp.html', email=email)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        remember = True if request.form.get('remember') else False
        
        user = User.query.filter_by(email=email).first()
        if not user or not user.check_password(password):
            flash('Invalid email or password.', 'danger')
            return render_template('auth/login.html')
            
        if not user.is_verified:
            # Re-generate OTP
            otp = generate_otp()
            user.otp_code = otp
            user.otp_expiry = datetime.utcnow() + timedelta(minutes=10)
            db.session.commit()
           
            
            session['verify_email'] = email
            flash('Email verification pending. Please verify OTP code logged in console.', 'info')
            return redirect(url_for('auth.verify_otp'))
            
        login_user(user, remember=remember)
        return redirect(url_for('index'))
        
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have logged out.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    if request.method == 'POST':
        email = request.form.get('email')
        user = User.query.filter_by(email=email).first()
        if user:
            otp = generate_otp()
            user.otp_code = otp
            user.otp_expiry = datetime.utcnow() + timedelta(minutes=10)
            db.session.commit()
            
           # Log the OTP for testing purposes since we don't have SMTP

            print(f"\n========================================")
            print(f"[OTP SYSTEM] Generated verification code for {email}: {otp}")
            print(f"========================================\n")
            session['reset_email'] = email
            flash('Password reset code printed to terminal console.', 'info')
            return redirect(url_for('auth.reset_password'))
        else:
            flash('No account registered with that email.', 'danger')
            
    return render_template('auth/forgot_password.html')

@auth_bp.route('/reset-password', methods=['GET', 'POST'])
def reset_password():
    email = session.get('reset_email')
    if not email:
        flash('Unauthorized workflow.', 'danger')
        return redirect(url_for('auth.forgot_password'))
        
    if request.method == 'POST':
        otp_input = request.form.get('otp')
        new_password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        
        if user and user.otp_code == otp_input and user.otp_expiry > datetime.utcnow():
            user.set_password(new_password)
            user.otp_code = None
            user.otp_expiry = None
            db.session.commit()
            
            session.pop('reset_email', None)
            flash('Password has been reset successfully. You can now login.', 'success')
            return redirect(url_for('auth.login'))
        else:
            flash('Invalid or expired OTP. Please try again.', 'danger')
            
    return render_template('auth/reset_password.html')

# JWT token retrieval route for APIs
@auth_bp.route('/api-token', methods=['POST'])
def get_api_token():
    from flask import current_app
    data = request.get_json() or {}
    email = data.get('email')
    password = data.get('password')
    
    if not email or not password:
        return jsonify({"message": "Missing credentials"}), 400
        
    user = User.query.filter_by(email=email).first()
    if user and user.check_password(password) and user.is_verified:
        payload = {
            'user_id': user.id,
            'role': user.role,
            'exp': datetime.utcnow() + timedelta(hours=2)
        }
        token = jwt.encode(payload, current_app.config['JWT_SECRET_KEY'], algorithm='HS256')
        return jsonify({"token": token, "role": user.role})
        
    return jsonify({"message": "Invalid credentials or email unverified"}), 401
