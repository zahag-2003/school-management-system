import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
import os

DATABASE = 'database.db'

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    if os.path.exists(DATABASE):
        os.remove(DATABASE)
    
    conn = get_db()
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            full_name TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            class TEXT NOT NULL,
            parent_phone TEXT NOT NULL,
            assigned_teacher INTEGER,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (assigned_teacher) REFERENCES users (id)
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            date DATE NOT NULL,
            status TEXT NOT NULL,
            marked_by INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students (id),
            FOREIGN KEY (marked_by) REFERENCES users (id)
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS gate_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            entry_time TIMESTAMP,
            exit_time TIMESTAMP,
            marked_by INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students (id),
            FOREIGN KEY (marked_by) REFERENCES users (id)
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            message TEXT NOT NULL,
            status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students (id)
        )
    ''')
    
    conn.execute('''
        CREATE TABLE IF NOT EXISTS fees (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            amount REAL NOT NULL,
            payment_date DATE,
            status TEXT DEFAULT 'pending',
            due_date DATE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students (id)
        )
    ''')
    
    default_users = [
        ('admin', generate_password_hash('admin123'), 'admin', 'مدير النظام'),
        ('teacher', generate_password_hash('teacher123'), 'teacher', 'أستاذ'),
        ('director', generate_password_hash('director123'), 'director', 'مدير المؤسسة'),
        ('supervisor', generate_password_hash('supervisor123'), 'supervisor', 'مراقب'),
        ('accountant', generate_password_hash('accountant123'), 'accountant', 'مقتصد'),
        ('gatekeeper', generate_password_hash('gate123'), 'gatekeeper', 'حاجب'),
        ('0555123456', generate_password_hash('parent123'), 'parent', 'ولي أمر'),
        ('0555234567', generate_password_hash('parent123'), 'parent', 'ولي أمر 2'),
        ('0555345678', generate_password_hash('parent123'), 'parent', 'ولي أمر 3'),
    ]
    
    for user in default_users:
        try:
            conn.execute('INSERT INTO users (username, password, role, full_name) VALUES (?, ?, ?, ?)', user)
        except sqlite3.IntegrityError:
            pass
    
    sample_students = [
        ('محمد أحمد', 'الثالثة متوسط', '0555123456', 2),
        ('فاطمة بنت علي', 'الثالثة متوسط', '0555123456', 2),
        ('عبد الله سالم', 'الثالثة متوسط', '0555234567', 2),
        ('نور الهدى', 'الثالثة متوسط', '0555234567', 2),
        ('يوسف كريم', 'الثالثة متوسط', '0555345678', 2),
    ]
    
    for student in sample_students:
        conn.execute('INSERT INTO students (name, class, parent_phone, assigned_teacher) VALUES (?, ?, ?, ?)', student)
    
    conn.commit()
    
    students = conn.execute('SELECT id FROM students').fetchall()
    for student in students:
        conn.execute('''
            INSERT INTO fees (student_id, amount, due_date, status)
            VALUES (?, 5000, DATE('now', '+30 days'), 'pending')
        ''', (student['id'],))
    
    conn.commit()
    conn.close()

def create_notification(student_id, message):
    conn = get_db()
    conn.execute('INSERT INTO notifications (student_id, message) VALUES (?, ?)', (student_id, message))
    conn.commit()
    conn.close()
    print(f"📱 NOTIFICATION: {message}")

# Add student_cards table to init_db function
# Insert this after creating the fees table in init_db()

def add_student_cards_table():
    conn = get_db()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS student_cards (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL UNIQUE,
            card_number TEXT UNIQUE NOT NULL,
            issue_date DATE NOT NULL,
            expiry_date DATE,
            is_active INTEGER DEFAULT 1,
            qr_code TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students (id)
        )
    ''')
    conn.commit()
    conn.close()

# Add this to init_db() after creating fees table
# add_student_cards_table()

def create_student_accounts():
    """Create login accounts for all students"""
    conn = get_db()
    
    # Get all students
    students = conn.execute('SELECT id, name FROM students').fetchall()
    
    for student in students:
        # Create username from name (remove spaces, Arabic to Latin simplified)
        username = f"student_{student['id']}"
        password = generate_password_hash(f"student{student['id']}123")
        
        # Check if account already exists
        existing = conn.execute('SELECT id FROM student_users WHERE student_id = ?', (student['id'],)).fetchone()
        
        if not existing:
            conn.execute('''
                INSERT INTO student_users (student_id, username, password)
                VALUES (?, ?, ?)
            ''', (student['id'], username, password))
            
            # Also add to users table for session management
            user_exists = conn.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
            if not user_exists:
                conn.execute('''
                    INSERT INTO users (username, password, role, full_name)
                    VALUES (?, ?, ?, ?)
                ''', (username, password, 'student', student['name']))
    
    conn.commit()
    conn.close()
    print("✅ Student accounts created successfully!")

# Call after adding students
# create_student_accounts()

# Add new tables for student role
def add_student_tables():
    conn = get_db()
    
    # Add evaluations table for student assessments
    conn.execute('''
        CREATE TABLE IF NOT EXISTS evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            teacher_id INTEGER NOT NULL,
            subject TEXT NOT NULL,
            evaluation_type TEXT NOT NULL,
            score REAL,
            max_score REAL DEFAULT 20,
            comment TEXT,
            evaluation_date DATE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students (id),
            FOREIGN KEY (teacher_id) REFERENCES users (id)
        )
    ''')
    
    # Add student credentials for login
    conn.execute('''
        CREATE TABLE IF NOT EXISTS student_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL UNIQUE,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            is_active INTEGER DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students (id)
        )
    ''')
    
    # Add timetable table
    conn.execute('''
        CREATE TABLE IF NOT EXISTS timetable (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            class TEXT NOT NULL,
            day_of_week INTEGER NOT NULL,
            subject TEXT NOT NULL,
            teacher_id INTEGER,
            start_time TEXT,
            end_time TEXT,
            room TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (teacher_id) REFERENCES users (id)
        )
    ''')
    
    # Add behavior notes
    conn.execute('''
        CREATE TABLE IF NOT EXISTS behavior_notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_id INTEGER NOT NULL,
            teacher_id INTEGER NOT NULL,
            note_type TEXT NOT NULL,
            note_text TEXT NOT NULL,
            note_date DATE NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (student_id) REFERENCES students (id),
            FOREIGN KEY (teacher_id) REFERENCES users (id)
        )
    ''')
    
    conn.commit()
    conn.close()

# Call this function after init_db
# add_student_tables()
