from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from functools import wraps
from models import get_db, create_notification
from datetime import date

bp = Blueprint('supervisor', __name__, url_prefix='/supervisor')

def supervisor_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'supervisor':
            flash('غير مصرح لك بالوصول إلى هذه الصفحة', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@bp.route('/attendance')
@supervisor_required
def attendance():
    supervisor_id = session.get('user_id')
    db = get_db()
    
    students = db.execute('SELECT * FROM students ORDER BY class, name').fetchall()
    
    today = date.today().isoformat()
    
    attendance_data = {}
    for student in students:
        att = db.execute('''
            SELECT status FROM attendance 
            WHERE student_id = ? AND date = ?
        ''', (student['id'], today)).fetchone()
        attendance_data[student['id']] = att['status'] if att else None
    
    return render_template('attendance.html', students=students, attendance_data=attendance_data, today=today)

@bp.route('/attendance/mark', methods=['POST'])
@supervisor_required
def mark_attendance():
    supervisor_id = session.get('user_id')
    attendance_date = request.form.get('date')
    
    db = get_db()
    students = db.execute('SELECT id, name, parent_phone FROM students').fetchall()
    
    for student in students:
        status = request.form.get(f'student_{student["id"]}')
        if status:
            existing = db.execute('''
                SELECT id FROM attendance 
                WHERE student_id = ? AND date = ?
            ''', (student['id'], attendance_date)).fetchone()
            
            if existing:
                db.execute('''
                    UPDATE attendance SET status = ?, marked_by = ? 
                    WHERE student_id = ? AND date = ?
                ''', (status, supervisor_id, student['id'], attendance_date))
            else:
                db.execute('''
                    INSERT INTO attendance (student_id, date, status, marked_by)
                    VALUES (?, ?, ?, ?)
                ''', (student['id'], attendance_date, status, supervisor_id))
            
            if status == 'absent':
                message = f"Your child {student['name']} is absent today"
                create_notification(student['id'], message)
    
    db.commit()
    flash('تم تسجيل الحضور بنجاح', 'success')
    return redirect(url_for('supervisor.attendance'))
