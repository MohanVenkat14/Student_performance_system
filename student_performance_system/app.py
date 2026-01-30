from flask import Flask, render_template, request, redirect, session, url_for
import mysql.connector
import pickle

app = Flask(__name__)
app.secret_key = "secretkey123"

# MySQL connection
db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Mohan@95501",
    database="student_performance_db"
)
cursor = db.cursor(dictionary=True)
model = pickle.load(open('model/student_risk_model.pkl', 'rb'))

# ---------------- HOME / LOGIN ----------------
@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        query = "SELECT * FROM users WHERE username=%s AND password=%s"
        cursor.execute(query, (username, password))
        user = cursor.fetchone()

        if user:
            session['username'] = user['username']
            session['role'] = user['role']
            session['roll_no'] = user['student_roll_no']

            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user['role'] == 'student':
                return redirect(url_for('student_dashboard'))
            elif user['role'] == 'parent':
                return redirect(url_for('parent_dashboard'))
        else:
            return "Invalid login credentials"

    return render_template('login.html')

# ---------------- ADMIN DASHBOARD ----------------
@app.route('/admin')
def admin_dashboard():
    if 'role' in session and session['role'] == 'admin':
        return render_template('admin.html')
    return redirect(url_for('login'))
# ---------------- ADD STUDENT ----------------
@app.route('/add_student', methods=['GET', 'POST'])
def add_student():
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))

    if request.method == 'POST':
        roll_no = request.form['roll_no']
        name = request.form['student_name']
        class_section = request.form['class_section']
        address = request.form['address']
        parent_name = request.form['parent_name']
        parent_contact = request.form['parent_contact']

        cursor.execute("""
            INSERT INTO students (roll_no, student_name, class_section, address, parent_name, parent_contact)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (roll_no, name, class_section, address, parent_name, parent_contact))

        db.commit()
        return redirect(url_for('view_students'))

    return render_template('add_student.html')


# ---------------- VIEW STUDENTS ----------------
@app.route('/view_students')
def view_students():
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))

    cursor.execute("SELECT * FROM students")
    students = cursor.fetchall()
    return render_template('view_students.html', students=students)
# ---------------- ADD ACADEMICS ----------------
@app.route('/add_academics/<roll_no>', methods=['GET', 'POST'])
def add_academics(roll_no):
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))

    if request.method == 'POST':
        data = (
            roll_no,
            request.form['sem1'], request.form['sem2'], request.form['sem3'], request.form['sem4'],
            request.form['sem5'], request.form['sem6'], request.form['sem7'], request.form['sem8'],
            request.form['attendance'], request.form['behavior']
        )

        cursor.execute("""
            INSERT INTO academics
            (roll_no, sem1_gpa, sem2_gpa, sem3_gpa, sem4_gpa,
             sem5_gpa, sem6_gpa, sem7_gpa, sem8_gpa,
             attendance_percentage, behavior_score)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, data)

        db.commit()
        return redirect(url_for('view_students'))

    return render_template('add_academics.html', roll_no=roll_no)

# ---------------- VIEW ACADEMICS (STUDENT & PARENT) ----------------
@app.route('/view_academics')
def view_academics():
    if 'role' not in session or session['role'] not in ['student', 'parent']:
        return redirect(url_for('login'))

    roll_no = session['roll_no']

    cursor.execute("""
    SELECT 
        s.roll_no,
        s.student_name,
        s.class_section,
        a.sem1_gpa, a.sem2_gpa, a.sem3_gpa, a.sem4_gpa,
        a.sem5_gpa, a.sem6_gpa, a.sem7_gpa, a.sem8_gpa,
        a.attendance_percentage,
        a.behavior_score,
        p.risk_level
    FROM students s
    JOIN academics a ON s.roll_no = a.roll_no
    LEFT JOIN predictions p ON s.roll_no = p.roll_no
    WHERE s.roll_no = %s
""", (session['roll_no'],))



    data = cursor.fetchone()
    return render_template('view_academics.html', data=data)

# ---------------- PREDICT RISK ----------------
@app.route('/predict/<roll_no>')
def predict_risk(roll_no):
    if 'role' not in session or session['role'] != 'admin':
        return redirect(url_for('login'))

    cursor.execute("""
        SELECT sem1_gpa, sem2_gpa, sem3_gpa, sem4_gpa,
               sem5_gpa, sem6_gpa, sem7_gpa, sem8_gpa,
               attendance_percentage, behavior_score
        FROM academics
        WHERE roll_no = %s
    """, (roll_no,))

    data = cursor.fetchone()

    if not data:
        return "Academic data not found"

    X = [[
        data['sem1_gpa'], data['sem2_gpa'], data['sem3_gpa'], data['sem4_gpa'],
        data['sem5_gpa'], data['sem6_gpa'], data['sem7_gpa'], data['sem8_gpa'],
        data['attendance_percentage'], data['behavior_score']
    ]]

    prediction = model.predict(X)[0]

    risk_map = {0: 'Low', 1: 'Medium', 2: 'High'}
    risk_level = risk_map[prediction]

    cursor.execute("""
        INSERT INTO predictions (roll_no, risk_level, prediction_date)
        VALUES (%s, %s, CURDATE())
        ON DUPLICATE KEY UPDATE
        risk_level=%s, prediction_date=CURDATE()
    """, (roll_no, risk_level, risk_level))

    db.commit()

    return redirect(url_for('view_students'))

# ---------------- STUDENT DASHBOARD ----------------
@app.route('/student')
def student_dashboard():
    if 'role' in session and session['role'] == 'student':
        return render_template('student.html')
    return redirect(url_for('login'))

# ---------------- PARENT DASHBOARD ----------------
@app.route('/parent')
def parent_dashboard():
    if 'role' in session and session['role'] == 'parent':
        return render_template('parent.html')
    return redirect(url_for('login'))

# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


if __name__ == '__main__':
    app.run(debug=True)