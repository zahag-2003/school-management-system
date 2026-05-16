from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from functools import wraps
from models import get_db
from werkzeug.security import generate_password_hash

bp = Blueprint('admin', __name__, url_prefix='/admin')

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if session.get('role') != 'admin':
            flash('غير مصرح لك بالوصول إلى هذه الصفحة', 'error')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

@bp.route('/users')
@admin_required
def users():
    db = get_db()
    users = db.execute('SELECT * FROM users ORDER BY created_at DESC').fetchall()
    return render_template('users.html', users=users)

@bp.route('/users/create', methods=['GET', 'POST'])
@admin_required
def create_user():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        role = request.form.get('role')
        full_name = request.form.get('full_name')
        
        db = get_db()
        try:
            db.execute(
                'INSERT INTO users (username, password, role, full_name) VALUES (?, ?, ?, ?)',
                (username, generate_password_hash(password), role, full_name)
            )
            db.commit()
            flash('تم إنشاء المستخدم بنجاح', 'success')
            return redirect(url_for('admin.users'))
        except Exception as e:
            flash('خطأ في إنشاء المستخدم', 'error')
    
    return render_template('create_user.html')

@bp.route('/users/delete/<int:user_id>')
@admin_required
def delete_user(user_id):
    if user_id == session.get('user_id'):
        flash('لا يمكن حذف حسابك الحالي', 'error')
        return redirect(url_for('admin.users'))
    
    db = get_db()
    db.execute('DELETE FROM users WHERE id = ?', (user_id,))
    db.commit()
    flash('تم حذف المستخدم بنجاح', 'success')
    return redirect(url_for('admin.users'))

@bp.route('/students')
@admin_required
def students():
    db = get_db()
    students = db.execute('''
        SELECT s.*, u.full_name as teacher_name 
        FROM students s
        LEFT JOIN users u ON s.assigned_teacher = u.id
        ORDER BY s.created_at DESC
    ''').fetchall()
    return render_template('students.html', students=students)

@bp.route('/students/create', methods=['GET', 'POST'])
@admin_required
def create_student():
    if request.method == 'POST':
        name = request.form.get('name')
        class_name = request.form.get('class')
        parent_phone = request.form.get('parent_phone')
        assigned_teacher = request.form.get('assigned_teacher')
        
        db = get_db()
        db.execute(
            'INSERT INTO students (name, class, parent_phone, assigned_teacher) VALUES (?, ?, ?, ?)',
            (name, class_name, parent_phone, assigned_teacher)
        )
        db.commit()
        flash('تم إضافة التلميذ بنجاح', 'success')
        return redirect(url_for('admin.students'))
    
    db = get_db()
    teachers = db.execute("SELECT * FROM users WHERE role = 'teacher'").fetchall()
    return render_template('create_student.html', teachers=teachers)

@bp.route('/students/delete/<int:student_id>')
@admin_required
def delete_student(student_id):
    db = get_db()
    db.execute('DELETE FROM students WHERE id = ?', (student_id,))
    db.commit()
    flash('تم حذف التلميذ بنجاح', 'success')
    return redirect(url_for('admin.students'))
