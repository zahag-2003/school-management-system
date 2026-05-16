from functools import wraps
from flask import session, flash, redirect, url_for
from datetime import datetime, timedelta
import re

def role_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'role' not in session:
                flash('الرجاء تسجيل الدخول أولاً', 'error')
                return redirect(url_for('auth.login'))
            
            if session['role'] not in roles:
                flash('غير مصرح لك بالوصول إلى هذه الصفحة', 'error')
                return redirect(url_for('dashboard'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def validate_phone(phone):
    pattern = r'^(05|06|07)[0-9]{8}$'
    return re.match(pattern, phone) is not None

def format_date(date_str):
    if not date_str:
        return ''
    try:
        dt = datetime.fromisoformat(date_str)
        return dt.strftime('%Y/%m/%d')
    except:
        return date_str

def calculate_attendance_rate(attendance_list):
    if not attendance_list:
        return 0
    total = len(attendance_list)
    present = sum(1 for a in attendance_list if a.get('status') == 'present')
    return (present / total * 100) if total > 0 else 0

def get_current_week_dates():
    today = datetime.now()
    start = today - timedelta(days=today.weekday())
    week_dates = [start + timedelta(days=i) for i in range(7)]
    return [d.date().isoformat() for d in week_dates]

def generate_report_summary(attendance_data):
    summary = {
        'total_students': 0,
        'present_today': 0,
        'absent_today': 0,
        'weekly_attendance': {}
    }
    
    for data in attendance_data:
        summary['total_students'] += 1
        if data.get('today_status') == 'present':
            summary['present_today'] += 1
        elif data.get('today_status') == 'absent':
            summary['absent_today'] += 1
    
    return summary
