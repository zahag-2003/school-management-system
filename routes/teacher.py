from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from functools import wraps
from models import get_db, create_notification
from datetime import date

bp = Blueprint('teacher', __name__, url_prefix='/teacher')

def teacher_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'teacher':
            flash('غير مصرح لك بالوصول إلى هذه الصفحة', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@bp.route('/attendance')
@teacher_required
def attendance():
    teacher_id = session.get('user_id')
    db = get_db()
    
    students = db.execute('''
        SELECT * FROM students 
        WHERE assigned_teacher = ?
        ORDER BY name
    ''', (teacher_id,)).fetchall()
    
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
@teacher_required
def mark_attendance():
    teacher_id = session.get('user_id')
    attendance_date = request.form.get('date')
    
    db = get_db()
    students = db.execute('''
        SELECT id, name, parent_phone FROM students 
        WHERE assigned_teacher = ?
    ''', (teacher_id,)).fetchall()
    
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
                ''', (status, teacher_id, student['id'], attendance_date))
            else:
                db.execute('''
                    INSERT INTO attendance (student_id, date, status, marked_by)
                    VALUES (?, ?, ?, ?)
                ''', (student['id'], attendance_date, status, teacher_id))
            
            if status == 'absent':
                message = f"Your child {student['name']} is absent today"
                create_notification(student['id'], message)
    
    db.commit()
    flash('تم تسجيل الحضور بنجاح', 'success')
    return redirect(url_for('teacher.attendance'))

@bp.route('/students')
@teacher_required
def students():
    teacher_id = session.get('user_id')
    db = get_db()
    
    students = db.execute('''
        SELECT * FROM students 
        WHERE assigned_teacher = ?
        ORDER BY name
    ''', (teacher_id,)).fetchall()
    
    return render_template('teacher_students.html', students=students)

@bp.route('/evaluate/<int:student_id>', methods=['GET', 'POST'])
@teacher_required
def evaluate_student(student_id):
    teacher_id = session.get('user_id')
    db = get_db()
    
    # Verify student belongs to this teacher
    student = db.execute('''
        SELECT * FROM students 
        WHERE id = ? AND assigned_teacher = ?
    ''', (student_id, teacher_id)).fetchone()
    
    if not student:
        flash('لا يمكنك تقييم هذا التلميذ', 'error')
        return redirect(url_for('teacher.students'))
    
    if request.method == 'POST':
        subject = request.form.get('subject')
        evaluation_type = request.form.get('evaluation_type')
        score = request.form.get('score')
        max_score = request.form.get('max_score', 20)
        comment = request.form.get('comment')
        evaluation_date = request.form.get('evaluation_date')
        
        db.execute('''
            INSERT INTO evaluations (student_id, teacher_id, subject, evaluation_type, score, max_score, comment, evaluation_date)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (student_id, teacher_id, subject, evaluation_type, score, max_score, comment, evaluation_date))
        db.commit()
        
        flash('تم تسجيل التقييم بنجاح', 'success')
        return redirect(url_for('teacher.students'))
    
    return render_template('evaluate_student.html', student=student)

@bp.route('/behavior_note/<int:student_id>', methods=['GET', 'POST'])
@teacher_required
def add_behavior_note(student_id):
    teacher_id = session.get('user_id')
    db = get_db()
    
    student = db.execute('''
        SELECT * FROM students 
        WHERE id = ? AND assigned_teacher = ?
    ''', (student_id, teacher_id)).fetchone()
    
    if not student:
        flash('لا يمكنك إضافة ملاحظة لهذا التلميذ', 'error')
        return redirect(url_for('teacher.students'))
    
    if request.method == 'POST':
        note_type = request.form.get('note_type')
        note_text = request.form.get('note_text')
        note_date = request.form.get('note_date')
        
        db.execute('''
            INSERT INTO behavior_notes (student_id, teacher_id, note_type, note_text, note_date)
            VALUES (?, ?, ?, ?, ?)
        ''', (student_id, teacher_id, note_type, note_text, note_date))
        db.commit()
        
        flash('تم إضافة الملاحظة بنجاح', 'success')
        return redirect(url_for('teacher.students'))
    
    return render_template('behavior_note.html', student=student)
