from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from functools import wraps
from models import get_db

bp = Blueprint('accountant', __name__, url_prefix='/accountant')

def accountant_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'accountant':
            flash('غير مصرح لك بالوصول إلى هذه الصفحة', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@bp.route('/fees')
@accountant_required
def fees():
    db = get_db()
    
    fees = db.execute('''
        SELECT f.*, s.name as student_name, s.class as student_class
        FROM fees f
        JOIN students s ON f.student_id = s.id
        ORDER BY f.status, f.due_date
    ''').fetchall()
    
    stats = {
        'total': db.execute('SELECT SUM(amount) FROM fees WHERE status = "pending"').fetchone()[0] or 0,
        'paid': db.execute('SELECT SUM(amount) FROM fees WHERE status = "paid"').fetchone()[0] or 0,
        'pending': db.execute('SELECT COUNT(*) FROM fees WHERE status = "pending"').fetchone()[0]
    }
    
    return render_template('fees.html', fees=fees, stats=stats)

@bp.route('/fees/mark_paid/<int:fee_id>')
@accountant_required
def mark_paid(fee_id):
    db = get_db()
    from datetime import date
    
    db.execute('''
        UPDATE fees 
        SET status = 'paid', payment_date = ? 
        WHERE id = ?
    ''', (date.today().isoformat(), fee_id))
    db.commit()
    
    flash('تم تسجيل الدفع بنجاح', 'success')
    return redirect(url_for('accountant.fees'))
