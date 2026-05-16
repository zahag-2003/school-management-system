from flask import Blueprint, render_template, session, flash, redirect, url_for
from functools import wraps
from models import get_db

bp = Blueprint('parent', __name__, url_prefix='/parent')

def parent_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'parent':
            flash('غير مصرح لك بالوصول إلى هذه الصفحة', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@bp.route('/children')
@parent_required
def children():
    parent_phone = session.get('username')
    db = get_db()
    
    children = db.execute('''
        SELECT * FROM students 
        WHERE parent_phone = ?
        ORDER BY name
    ''', (parent_phone,)).fetchall()
    
    for child in children:
        attendance = db.execute('''
            SELECT date, status FROM attendance 
            WHERE student_id = ? 
            ORDER BY date DESC 
            LIMIT 10
        ''', (child['id'],)).fetchall()
        child['attendance'] = attendance
    
    return render_template('parent_children.html', children=children)

@bp.route('/child/<int:child_id>')
@parent_required
def child_detail(child_id):
    parent_phone = session.get('username')
    db = get_db()
    
    child = db.execute('''
        SELECT * FROM students 
        WHERE id = ? AND parent_phone = ?
    ''', (child_id, parent_phone)).fetchone()
    
    if not child:
        flash('التلميذ غير موجود', 'error')
        return redirect(url_for('parent.children'))
    
    attendance = db.execute('''
        SELECT date, status FROM attendance 
        WHERE student_id = ? 
        ORDER BY date DESC 
        LIMIT 30
    ''', (child_id,)).fetchall()
    
    gate_logs = db.execute('''
        SELECT * FROM gate_logs 
        WHERE student_id = ? 
        ORDER BY created_at DESC 
        LIMIT 10
    ''', (child_id,)).fetchall()
    
    return render_template('child_detail.html', child=child, attendance=attendance, gate_logs=gate_logs)
