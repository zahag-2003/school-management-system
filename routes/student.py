from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from functools import wraps
from models import get_db
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash

bp = Blueprint('student', __name__, url_prefix='/student')

def student_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'student':
            flash('غير مصرح لك بالوصول إلى هذه الصفحة', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@bp.route('/dashboard')
@student_required
def dashboard():
    student_id = session.get('student_id')
    db = get_db()
    
    # Get student info
    student = db.execute('''
        SELECT s.*, u.full_name as teacher_name 
        FROM students s
        LEFT JOIN users u ON s.assigned_teacher = u.id
        WHERE s.id = ?
    ''', (student_id,)).fetchone()
    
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
        LIMIT 7
    ''', (student_id,)).fetchall()
    
    # Get evaluations
    evaluations = db.execute('''
        SELECT * FROM evaluations
        WHERE student_id = ?
        ORDER BY evaluation_date DESC
        LIMIT 10
    ''', (student_id,)).fetchall()
    
    # Get behavior notes
    behavior_notes = db.execute('''
        SELECT * FROM behavior_notes
        WHERE student_id = ?
        ORDER BY note_date DESC
        LIMIT 5
    ''', (student_id,)).fetchall()
    
    return render_template('student_dashboard.html', 
                         student=student,
                         attendance_stats=attendance_stats,
                         present_rate=present_rate,
                         recent_attendance=recent_attendance,
                         evaluations=evaluations,
                         behavior_notes=behavior_notes)

@bp.route('/card')
@student_required
def card():
    student_id = session.get('student_id')
    db = get_db()
    
    student = db.execute('''
        SELECT s.*, u.full_name as teacher_name, sc.card_number, sc.issue_date, sc.expiry_date, sc.qr_code
        FROM students s
        LEFT JOIN users u ON s.assigned_teacher = u.id
        LEFT JOIN student_cards sc ON s.id = sc.student_id
        WHERE s.id = ?
    ''', (student_id,)).fetchone()
    
    return render_template('student_card_view.html', student=student)

@bp.route('/attendance')
@student_required
def attendance():
    student_id = session.get('student_id')
    db = get_db()
    
    # Get monthly attendance
    monthly_attendance = db.execute('''
        SELECT date, status FROM attendance
        WHERE student_id = ?
        AND date >= DATE('now', '-30 days')
        ORDER BY date DESC
    ''', (student_id,)).fetchall()
    
    # Calculate statistics
    total_days = len(monthly_attendance)
    present_days = sum(1 for a in monthly_attendance if a['status'] == 'present')
    absent_days = sum(1 for a in monthly_attendance if a['status'] == 'absent')
    
    present_rate = (present_days / total_days * 100) if total_days > 0 else 0
    
    return render_template('student_attendance.html', 
                         attendance=monthly_attendance,
                         present_days=present_days,
                         absent_days=absent_days,
                         total_days=total_days,
                         present_rate=present_rate)

@bp.route('/evaluations')
@student_required
def evaluations():
    student_id = session.get('student_id')
    db = get_db()
    
    # Get all evaluations
    evaluations = db.execute('''
        SELECT e.*, u.full_name as teacher_name
        FROM evaluations e
        LEFT JOIN users u ON e.teacher_id = u.id
        WHERE e.student_id = ?
        ORDER BY e.evaluation_date DESC
    ''', (student_id,)).fetchall()
    
    # Group by subject
    subjects = {}
    for eval in evaluations:
        if eval['subject'] not in subjects:
            subjects[eval['subject']] = []
        subjects[eval['subject']].append(eval)
    
    # Calculate average per subject
    averages = {}
    for subject, evals in subjects.items():
        total_score = sum(e['score'] for e in evals if e['score'])
        total_max = sum(e['max_score'] for e in evals)
        averages[subject] = (total_score / total_max * 20) if total_max > 0 else 0
    
    return render_template('student_evaluations.html', 
                         evaluations=evaluations,
                         subjects=subjects,
                         averages=averages)

@bp.route('/timetable')
@student_required
def timetable():
    student_id = session.get('student_id')
    db = get_db()
    
    # Get student class
    student = db.execute('SELECT class FROM students WHERE id = ?', (student_id,)).fetchone()
    
    if student:
        # Get timetable for this class
        timetable = db.execute('''
            SELECT t.*, u.full_name as teacher_name
            FROM timetable t
            LEFT JOIN users u ON t.teacher_id = u.id
            WHERE t.class = ?
            ORDER BY t.day_of_week, t.start_time
        ''', (student['class'],)).fetchall()
        
        # Organize by day
        days = {
            0: 'الأحد',
            1: 'الإثنين', 
            2: 'الثلاثاء',
            3: 'الأربعاء',
            4: 'الخميس',
            5: 'الجمعة',
            6: 'السبت'
        }
        
        schedule = {}
        for day_num in range(7):
            schedule[day_num] = {
                'name': days[day_num],
                'lessons': [t for t in timetable if t['day_of_week'] == day_num]
            }
    
    return render_template('student_timetable.html', schedule=schedule)

@bp.route('/behavior')
@student_required
def behavior():
    student_id = session.get('student_id')
    db = get_db()
    
    notes = db.execute('''
        SELECT b.*, u.full_name as teacher_name
        FROM behavior_notes b
        LEFT JOIN users u ON b.teacher_id = u.id
        WHERE b.student_id = ?
        ORDER BY b.note_date DESC
    ''', (student_id,)).fetchall()
    
    # Statistics
    positive_notes = sum(1 for n in notes if n['note_type'] == 'positive')
    negative_notes = sum(1 for n in notes if n['note_type'] == 'negative')
    warning_notes = sum(1 for n in notes if n['note_type'] == 'warning')
    
    return render_template('student_behavior.html', 
                         notes=notes,
                         positive_notes=positive_notes,
                         negative_notes=negative_notes,
                         warning_notes=warning_notes)

@bp.route('/profile')
@student_required
def profile():
    student_id = session.get('student_id')
    db = get_db()
    
    student = db.execute('''
        SELECT s.*, u.full_name as teacher_name
        FROM students s
        LEFT JOIN users u ON s.assigned_teacher = u.id
        WHERE s.id = ?
    ''', (student_id,)).fetchone()
    
    return render_template('student_profile.html', student=student)
