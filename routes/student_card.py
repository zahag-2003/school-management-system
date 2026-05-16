from flask import Blueprint, render_template, request, redirect, url_for, flash, session, send_file
from functools import wraps
from models import get_db
from datetime import datetime, timedelta
import qrcode
import io
import base64
from werkzeug.security import generate_password_hash

bp = Blueprint('student_card', __name__, url_prefix='/student-card')

def admin_or_teacher_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') not in ['admin', 'teacher']:
            flash('غير مصرح لك بالوصول إلى هذه الصفحة', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@bp.route('/generate/<int:student_id>')
@admin_or_teacher_required
def generate_card(student_id):
    db = get_db()
    
    # Get student information
    student = db.execute('''
        SELECT s.*, u.full_name as teacher_name 
        FROM students s
        LEFT JOIN users u ON s.assigned_teacher = u.id
        WHERE s.id = ?
    ''', (student_id,)).fetchone()
    
    if not student:
        flash('التلميذ غير موجود', 'error')
        return redirect(url_for('admin.students' if session.get('role') == 'admin' else 'teacher.students'))
    
    # Check if card already exists
    existing_card = db.execute('SELECT * FROM student_cards WHERE student_id = ?', (student_id,)).fetchone()
    
    if not existing_card:
        # Generate unique card number
        card_number = f"DZ-{student_id:06d}-{datetime.now().year}"
        
        # Generate QR code data
        qr_data = f"Student ID: {student_id}\nName: {student['name']}\nClass: {student['class']}\nCard: {card_number}"
        
        # Create QR code
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(qr_data)
        qr.make(fit=True)
        img = qr.make_image(fill_color="black", back_color="white")
        
        # Convert QR code to base64
        buffered = io.BytesIO()
        img.save(buffered, format="PNG")
        qr_base64 = base64.b64encode(buffered.getvalue()).decode()
        
        # Insert card into database
        db.execute('''
            INSERT INTO student_cards (student_id, card_number, issue_date, expiry_date, qr_code)
            VALUES (?, ?, ?, ?, ?)
        ''', (student_id, card_number, datetime.now().date().isoformat(), 
              (datetime.now() + timedelta(days=365)).date().isoformat(), qr_base64))
        db.commit()
        
        flash('تم إنشاء بطاقة الطالب بنجاح', 'success')
    else:
        qr_base64 = existing_card['qr_code']
        card_number = existing_card['card_number']
    
    # Get attendance statistics
    attendance_stats = db.execute('''
        SELECT 
            COUNT(CASE WHEN status = 'present' THEN 1 END) as present,
            COUNT(CASE WHEN status = 'absent' THEN 1 END) as absent,
            COUNT(*) as total
        FROM attendance
        WHERE student_id = ?
        AND date >= DATE('now', '-30 days')
    ''', (student_id,)).fetchone()
    
    present_rate = (attendance_stats['present'] / attendance_stats['total'] * 100) if attendance_stats['total'] > 0 else 0
    
    # Get recent attendance
    recent_attendance = db.execute('''
        SELECT date, status FROM attendance
        WHERE student_id = ?
        ORDER BY date DESC
        LIMIT 10
    ''', (student_id,)).fetchall()
    
    return render_template('student_card.html', 
                         student=student, 
                         qr_code=qr_base64,
                         card_number=card_number,
                         attendance_stats=attendance_stats,
                         present_rate=present_rate,
                         recent_attendance=recent_attendance)

@bp.route('/view/<int:student_id>')
def view_card(student_id):
    db = get_db()
    
    student = db.execute('''
        SELECT s.*, u.full_name as teacher_name, sc.card_number, sc.issue_date, sc.expiry_date, sc.qr_code
        FROM students s
        LEFT JOIN users u ON s.assigned_teacher = u.id
        LEFT JOIN student_cards sc ON s.id = sc.student_id
        WHERE s.id = ?
    ''', (student_id,)).fetchone()
    
    if not student:
        flash('التلميذ غير موجود', 'error')
        return redirect(url_for('index'))
    
    # Check if parent is viewing their child
    if session.get('role') == 'parent':
        parent_phone = session.get('username')
        if student['parent_phone'] != parent_phone:
            flash('غير مصرح لك بمشاهدة هذه البطاقة', 'error')
            return redirect(url_for('parent.children'))
    
    return render_template('view_student_card.html', student=student)

@bp.route('/print/<int:student_id>')
def print_card(student_id):
    db = get_db()
    
    student = db.execute('''
        SELECT s.*, sc.card_number, sc.issue_date, sc.expiry_date, sc.qr_code
        FROM students s
        LEFT JOIN student_cards sc ON s.id = sc.student_id
        WHERE s.id = ?
    ''', (student_id,)).fetchone()
    
    if not student:
        flash('التلميذ غير موجود', 'error')
        return redirect(url_for('index'))
    
    return render_template('print_student_card.html', student=student)

@bp.route('/regenerate/<int:student_id>')
@admin_or_teacher_required
def regenerate_card(student_id):
    db = get_db()
    
    # Generate new card
    card_number = f"DZ-{student_id:06d}-{datetime.now().year}"
    qr_data = f"Student ID: {student_id}\nName: {student['name']}\nClass: {student['class']}\nCard: {card_number}"
    
    qr = qrcode.QRCode(version=1, box_size=10, border=5)
    qr.add_data(qr_data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    
    buffered = io.BytesIO()
    img.save(buffered, format="PNG")
    qr_base64 = base64.b64encode(buffered.getvalue()).decode()
    
    db.execute('''
        UPDATE student_cards 
        SET card_number = ?, issue_date = ?, expiry_date = ?, qr_code = ?
        WHERE student_id = ?
    ''', (card_number, datetime.now().date().isoformat(),
          (datetime.now() + timedelta(days=365)).date().isoformat(), 
          qr_base64, student_id))
    db.commit()
    
    flash('تم تجديد بطاقة الطالب بنجاح', 'success')
    return redirect(url_for('student_card.generate_card', student_id=student_id))
