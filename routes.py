from flask import Blueprint, render_template, request, redirect, url_for, session, jsonify
from dbhelper import *
import os
import pyqrcode
import base64

routes = Blueprint('routes', __name__)

image_upload = 'static/images/Register'
qrcode_upload = 'static/images/qrcode'


@routes.after_request
def no_cache(response):
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, post-check=0, pre-check=0, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'
    return response


@routes.route('/')
def home():
    return render_template('index.html', pagetitle="Attendance Checker")


@routes.route('/login', methods=['POST', 'GET'])
def user_login():
    if 'username' in session:
        return redirect(url_for('routes.list_students'))

    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if not username or not password:
            return render_template('login.html', pagetitle="Login", error="Please enter valid credentials.")

        user = get_user_by_credentials(username, password)
        if user:
            session['username'] = username
            return redirect(url_for('routes.list_students'))

        return render_template('login.html', pagetitle="Login", error="Invalid username or password.")

    return render_template('login.html', pagetitle="Login")


@routes.route('/logout')
def user_logout():
    session.pop('username', None)
    return redirect(url_for('routes.user_login'))


@routes.route('/students')
def list_students():
    if 'username' not in session:
        return redirect(url_for('routes.user_login'))

    students = get_users()
    return render_template('student.html', pagetitle="Student List", students=students)


@routes.route('/viewstudent')
def view_attendance():
    if 'username' in session:
        attendance_records = getall_records('attendance')
        return render_template('attendance.html', data=attendance_records, pagetitle="Attendance")
    return redirect(url_for('routes.user_login'))


@routes.route('/generate_qr', methods=['POST'])
def generate_qr_code():
    try:
        data = request.get_json()
        idno = data.get('idno')

        if not idno:
            return jsonify({"error": "idno is required"}), 400

        if not os.path.exists(qrcode_upload):
            os.makedirs(qrcode_upload)

        qr_path = os.path.join(qrcode_upload, f"{idno}.svg")
        if not os.path.exists(qr_path):
            qr = pyqrcode.create(idno)
            qr.svg(qr_path, scale=10)

        return jsonify({"qr_path": qr_path, "qr_data": idno})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@routes.route('/get_student/<idno>', methods=['GET'])
def fetch_student(idno):
    student = get_user(idno)
    if student:
        student_dict = dict(student)
        image_path = os.path.join(image_upload, f'{student_dict["idno"]}.png')
        student_dict['image'] = (
            url_for('static', filename=f'images/Register/{student_dict["idno"]}.png')
            if os.path.exists(image_path) else url_for('static', filename='images/default.png')
        )
        student_dict['qr_code'] = (
            url_for('static', filename=f'images/qrcode/{student_dict["idno"]}.png')
            if os.path.exists(os.path.join(qrcode_upload, f'{student_dict["idno"]}.png'))
            else url_for('static', filename='images/qrcode/default.png')
        )
        return jsonify(student_dict)
    return jsonify({"error": "Student not found"}), 404


@routes.route('/addstudent', methods=['GET', 'POST'])
def create_student():
    if 'username' not in session:
        return redirect(url_for('routes.user_login'))

    if request.method == 'POST':
        idno = request.form.get('idno')
        lastname = request.form.get('lastname')
        firstname = request.form.get('firstname')
        course = request.form.get('course')
        level = request.form.get('level')
        student_image_data = request.form.get('image_data')

        if not all([idno, lastname, firstname, course, level]):
            return redirect(url_for('routes.create_student'))

        # Check if student already exists
        if get_student_by_id(idno):
            return redirect(url_for('routes.create_student'))

        try:
            image_path = None
            if student_image_data:
                image_data = student_image_data.split(',')[1]
                image_path = os.path.join(image_upload, f"{idno}.png")
                with open(image_path, 'wb') as img_file:
                    img_file.write(base64.b64decode(image_data))

            qr_path = os.path.join(qrcode_upload, f"{idno}.svg")
            qr = pyqrcode.create(idno)
            qr.svg(qr_path, scale=10)

            # Add student to database
            if add_record('students', idno=idno, lastname=lastname, firstname=firstname, course=course, level=level, image=image_path, qrcode=qr_path):
                return redirect(url_for('routes.list_students'))
            else:
                return redirect(url_for('routes.create_student'))
        except Exception as e:
            print(f"Error creating student: {e}")
            return redirect(url_for('routes.create_student'))

    return render_template('addstudent.html', pagetitle="Add Student")

'''@app.route("/updatestudent", methods=['POST'])
def update_student():
    if not session.get("name"):
        return redirect("/")

    student_id = request.form['idno']
    lastname = request.form['lastname']
    firstname = request.form['firstname']
    course = request.form['course']
    level = request.form['level']

    sql = """UPDATE `students`
             SET `lastname` = ?, `firstname` = ?, `course` = ?, `level` = ?
             WHERE `idno` = ?"""

    with connect('studentinfo.db') as db:
        cursor = db.cursor()
        cursor.execute(sql, (lastname, firstname, course, level, student_id))
        db.commit()

    return redirect('/studentlist')'''
    
@routes.route('/updatestudent/<idno>', methods=['GET', 'POST'])
def update_student(idno):
    if 'username' not in session:
        return redirect(url_for('routes.user_login'))

    student = get_user(idno)
    if not student:
        return redirect(url_for('routes.list_students'))

    if request.method == 'POST':
        lastname = request.form.get('lastname')
        firstname = request.form.get('firstname')
        course = request.form.get('course')
        level = request.form.get('level')

        if not all([lastname, firstname, course, level]):
            return render_template(
                'editstudent.html',
                pagetitle="Edit Student",
                error="All fields are required.",
                student=student
            )

        try:
            sql = """UPDATE students
                     SET lastname = ?, firstname = ?, course = ?, level = ?
                     WHERE idno = ?"""
            with connect('studentinfo.db') as db:
                cursor = db.cursor()
                cursor.execute(sql, (lastname, firstname, course, level, idno))
                db.commit()

            return redirect(url_for('routes.list_students'))
        except Exception as e:
            return render_template(
                'editstudent.html',
                pagetitle="Edit Student",
                error="An error occurred while updating the record.",
                student=student
            )

    return render_template('editstudent.html', pagetitle="Edit Student", student=student)    

@routes.route('/delete_user', methods=['POST'])
def remove_student():
    idno = request.form['idno']
    student = get_user(idno)

    if student:
        if delete_record('students', idno=idno):
            try:
                image_path = student['image']
                qrcode_path = student['qrcode']
                if os.path.exists(image_path):
                    os.remove(image_path)
                if os.path.exists(qrcode_path):
                    os.remove(qrcode_path)
            except Exception:
                pass
    return redirect(url_for('routes.list_students'))


def get_users():
    return getall_records('students')


def get_user(idno):
    return get_student_by_id(idno)
