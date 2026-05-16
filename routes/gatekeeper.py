from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from functools import wraps
from models import get_db
from datetime import datetime

bp = Blueprint('gatekeeper', __name__, url_prefix='/gatekeeper')

def gatekeeper_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'gatekeeper':
            flash('غير مصرح لك بالوصول إلى هذه الصفحة', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@bp.route('/logs')
@gatekeeper_required
def logs():
    db = get_db()
    
    logs = db.execute('''
        SELECT g.*, s.name as student_name, s.class as student_class
        FROM gate_logs g
        JOIN students s ON g.student_id = s.id
        ORDER BY g.created_at DESC
        LIMIT 50
    ''').fetchall()
    
    return render_template('gate_logs.html', logs=logs)

@bp.route('/entry', methods=['GET', 'POST'])
@gatekeeper_required
def entry():
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        gatekeeper_id = session.get('user_id')
        
        db = get_db()
        
        student = db.execute('SELECT * FROM students WHERE id = ?', (student_id,)).fetchone()
        if not student:
            flash('التلميذ غير موجود', 'error')
            return redirect(url_for('gatekeeper.entry'))
        
        today = datetime.now().date().isoformat()
        open_entry = db.execute('''
            SELECT * FROM gate_logs 
            WHERE student_id = ? 
            AND DATE(entry_time) = ? 
            AND exit_time IS NULL
        ''', (student_id, today)).fetchone()
        
        if open_entry:
            flash('التلميذ لا يزال داخل المؤسسة', 'error')
        else:
            db.execute('''
                INSERT INTO gate_logs (student_id, entry_time, marked_by)
                VALUES (?, ?, ?)
            ''', (student_id, datetime.now().isoformat(), gatekeeper_id))
            db.commit()
            flash(f'تم تسجيل دخول التلميذ {student["name"]}', 'success')
        
        return redirect(url_for('gatekeeper.entry'))
    
    db = get_db()
    students = db.execute('SELECT * FROM students ORDER BY name').fetchall()
    return render_template('gate_entry.html', students=students)

@bp.route('/exit', methods=['GET', 'POST'])
@gatekeeper_required
def exit():
    if request.method == 'POST':
        student_id = request.form.get('student_id')
        gatekeeper_id = session.get('user_id')
        
        db = get_db()
        
        student = db.execute('SELECT * FROM students WHERE id = ?', (student_id,)).fetchone()
        if not student:
            flash('التلميذ غير موجود', 'error')
            return redirect(url_for('gatekeeper.exit'))
        
        today = datetime.now().date().isoformat()
        open_entry = db.execute('''
            SELECT * FROM gate_logs 
            WHERE student_id = ? 
            AND DATE(entry_time) = ? 
            AND exit_time IS NULL
        ''', (student_id, today)).fetchone()
        
        if open_entry:
            db.execute('''
                UPDATE gate_logs 
                SET exit_time = ? 
                WHERE id = ?
            ''', (datetime.now().isoformat(), open_entry['id']))
            db.commit()
            flash(f'تم تسجيل خروج التلميذ {student["name"]}', 'success')
        else:
            flash('لم يتم تسجيل دخول التلميذ اليوم', 'error')
        
        return redirect(url_for('gatekeeper.exit'))
    
    db = get_db()
    students = db.execute('SELECT * FROM students ORDER BY name').fetchall()
    return render_template('gate_exit.html', students=students)
