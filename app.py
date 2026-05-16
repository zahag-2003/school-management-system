from flask import Flask, render_template, redirect, url_for, flash, request, session
from flask_session import Session
from models import init_db, get_db
from routes import auth, admin, teacher, director, supervisor, parent, accountant, gatekeeper, student_card
import os
from datetime import datetime

app = Flask(__name__)
app.config['SECRET_KEY'] = 'school-management-secret-key-2024'
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_PERMANENT'] = False
Session(app)

# Register blueprints
app.register_blueprint(auth.bp)
app.register_blueprint(admin.bp)
app.register_blueprint(teacher.bp)
app.register_blueprint(director.bp)
app.register_blueprint(supervisor.bp)
app.register_blueprint(parent.bp)
app.register_blueprint(accountant.bp)
app.register_blueprint(gatekeeper.bp)
app.register_blueprint(student_card.bp)

@app.context_processor
def inject_now():
    return {'now': datetime.now()}

@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('auth.login'))

@app.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('auth.login'))
    
    role = session.get('role')
    db = get_db()
    
    stats = {}
    
    if role == 'admin':
        users_count = db.execute('SELECT COUNT(*) FROM users').fetchone()[0]
        students_count = db.execute('SELECT COUNT(*) FROM students').fetchone()[0]
        attendance_today = db.execute('''
            SELECT COUNT(*) FROM attendance 
            WHERE date = DATE('now')
        ''').fetchone()[0]
        gate_today = db.execute('''
            SELECT COUNT(*) FROM gate_logs 
            WHERE DATE(timestamp) = DATE('now')
        ''').fetchone()[0]
        
        stats = {
            'users': users_count,
            'students': students_count,
            'attendance': attendance_today,
            'gate': gate_today
        }
    
    elif role == 'teacher':
        teacher_id = session.get('user_id')
        students_count = db.execute('''
            SELECT COUNT(*) FROM students 
            WHERE assigned_teacher = ?
        ''', (teacher_id,)).fetchone()[0]
        
        attendance_today = db.execute('''
            SELECT COUNT(*) FROM attendance a
            JOIN students s ON a.student_id = s.id
            WHERE s.assigned_teacher = ? AND a.date = DATE('now')
        ''', (teacher_id,)).fetchone()[0]
        
        stats = {
            'students': students_count,
            'attendance': attendance_today
        }
    
    elif role == 'parent':
        parent_phone = session.get('username')
        children_count = db.execute('''
            SELECT COUNT(*) FROM students 
            WHERE parent_phone = ?
        ''', (parent_phone,)).fetchone()[0]
        
        stats = {
            'children': children_count
        }
    
    return render_template('dashboard.html', stats=stats)

if __name__ == '__main__':
    init_db()
    app.run(host='0.0.0.0', port=5000, debug=True)
