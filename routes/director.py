from flask import Blueprint, render_template, request, session, flash, redirect, url_for
from functools import wraps
from models import get_db
from datetime import datetime, timedelta

bp = Blueprint('director', __name__, url_prefix='/director')

def director_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'director':
            flash('غير مصرح لك بالوصول إلى هذه الصفحة', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@bp.route('/reports')
@director_required
def reports():
    db = get_db()
    
    week_ago = (datetime.now() - timedelta(days=7)).isoformat()
    
    attendance_stats = db.execute('''
        SELECT 
            date,
            COUNT(CASE WHEN status = 'present' THEN 1 END) as present,
            COUNT(CASE WHEN status = 'absent' THEN 1 END) as absent,
            COUNT(*) as total
        FROM attendance
        WHERE date >= ?
        GROUP BY date
        ORDER BY date DESC
    ''', (week_ago,)).fetchall()
    
    frequent_absences = db.execute('''
        SELECT 
            s.name,
            s.class,
            COUNT(*) as absences
        FROM attendance a
        JOIN students s ON a.student_id = s.id
        WHERE a.status = 'absent'
        GROUP BY s.id
        HAVING absences >= 2
        ORDER BY absences DESC
    ''').fetchall()
    
    return render_template('reports.html', 
                         attendance_stats=attendance_stats, 
                         frequent_absences=frequent_absences)
