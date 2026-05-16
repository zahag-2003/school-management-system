import sqlite3
from werkzeug.security import generate_password_hash

conn = sqlite3.connect('database.db')
cursor = conn.cursor()

# Add student_cards table
cursor.execute('''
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

# Add evaluations table
cursor.execute('''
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

# Add student_users table
cursor.execute('''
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
cursor.execute('''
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

# Add behavior_notes table
cursor.execute('''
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

# Create student accounts
students = cursor.execute('SELECT id, name FROM students').fetchall()

for student in students:
    username = f"student_{student[0]}"
    password = generate_password_hash(f"student{student[0]}123")
    
    # Check if already exists
    existing = cursor.execute('SELECT id FROM student_users WHERE student_id = ?', (student[0],)).fetchone()
    if not existing:
        cursor.execute('''
            INSERT INTO student_users (student_id, username, password)
            VALUES (?, ?, ?)
        ''', (student[0], username, password))
        
        # Add to users table
        user_exists = cursor.execute('SELECT id FROM users WHERE username = ?', (username,)).fetchone()
        if not user_exists:
            cursor.execute('''
                INSERT INTO users (username, password, role, full_name)
                VALUES (?, ?, ?, ?)
            ''', (username, password, 'student', student[1]))

# Add sample evaluations
sample_evaluations = [
    (2, 2, 'الرياضيات', 'اختبار', 15, 20, 'جيد جداً', '2024-03-15'),
    (2, 2, 'اللغة العربية', 'اختبار', 17, 20, 'ممتاز', '2024-03-14'),
    (3, 2, 'الرياضيات', 'فرض', 12, 20, 'مقبول', '2024-03-15'),
]

for eval_data in sample_evaluations:
    cursor.execute('''
        INSERT INTO evaluations (student_id, teacher_id, subject, evaluation_type, score, max_score, comment, evaluation_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    ''', eval_data)

# Add sample timetable
sample_timetable = [
    ('الثالثة متوسط', 0, 'الرياضيات', 2, '08:00', '09:30', 'قاعة 1'),
    ('الثالثة متوسط', 0, 'اللغة العربية', 2, '09:30', '11:00', 'قاعة 1'),
    ('الثالثة متوسط', 1, 'العلوم', 2, '08:00', '09:30', 'مخبر'),
]

for timetable_data in sample_timetable:
    cursor.execute('''
        INSERT INTO timetable (class, day_of_week, subject, teacher_id, start_time, end_time, room)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    ''', timetable_data)

conn.commit()
conn.close()

print("✅ Student tables and accounts created successfully!")
print("📝 Student login credentials:")
print("   Username: student_2, Password: student2123")
print("   Username: student_3, Password: student3123")
