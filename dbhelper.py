from sqlite3 import connect, Row
from datetime import datetime
import sqlite3

database = 'studentinfo.db'

conn = sqlite3.connect(database)
conn.execute("PRAGMA foreign_keys = ON;")
conn.close()

def postprocess(sql: str, params=()) -> bool:
    db = connect(database)
    cursor = db.cursor()
    try:
        cursor.execute(sql, params)
        db.commit()
        return cursor.rowcount > 0
    except Exception as e:
        print(f"Error: {e}")
        return False
    finally:
        cursor.close()
        db.close()

def getprocess(sql: str, params=()) -> list:
    db = connect(database)
    cursor = db.cursor()
    cursor.row_factory = Row
    try:
        cursor.execute(sql, params)
        data = cursor.fetchall()
        return data
    finally:
        cursor.close()
        db.close()

def getall_records(table: str) -> list:
    sql = f'SELECT * FROM `{table}`'
    return getprocess(sql)

def get_student_by_id(idno: str) -> dict:
    sql = 'SELECT * FROM students WHERE idno = ?'
    student = getprocess(sql, (idno,))
    return student[0] if student else None

def get_user_by_credentials(username: str, password: str) -> dict:
    sql = 'SELECT * FROM users WHERE username = ? AND password = ?'
    user = getprocess(sql, (username, password))
    return user[0] if user else None

def add_record(table: str, **kwargs) -> bool:
    keys = list(kwargs.keys())
    values = list(kwargs.values())
    fields = "`, `".join(keys)
    placeholders = ", ".join("?" * len(values))
    sql = f"INSERT INTO `{table}` (`{fields}`) VALUES ({placeholders})"
    return postprocess(sql, values)

def update_record(table: str, **kwargs) -> bool:
    keys = list(kwargs.keys())
    values = list(kwargs.values())
    set_clause = ", ".join([f"`{key}` = ?" for key in keys[1:]])
    sql = f"UPDATE `{table}` SET {set_clause} WHERE `{keys[0]}` = ?"
    return postprocess(sql, values[1:] + [values[0]])

def delete_record(table: str, **kwargs) -> bool:
    keys = list(kwargs.keys())
    values = list(kwargs.values())
    sql = f"DELETE FROM `{table}` WHERE `{keys[0]}` = ?"
    return postprocess(sql, (values[0],))

def insert_attendance(student):
    try:
        query = """
            INSERT INTO attendance (idno, firstname, lastname, course, level, time_attended)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        # Format current time as "Month, Day Year - hh:mm AM/PM"
        current_time = datetime.now().strftime('%B %d, %Y - %I:%M %p')
        return postprocess(query, (student['idno'], student['firstname'], student['lastname'], student['course'], student['level'], current_time))
    except Exception as e:
        print(f"Error inserting attendance: {e}")
        return False

def get_db():
    conn = sqlite3.connect(database)
    conn.row_factory = sqlite3.Row
    return conn

def mark_attendance(idno):
    conn = get_db()
    cursor = conn.cursor()
    try:
        current_time = datetime.now().strftime('%B %d, %Y - %I:%M %p')
        cursor.execute("INSERT INTO attendance (idno, timestamp) VALUES (?, ?)", (idno, current_time))
        conn.commit()
    except Exception as e:
        print(f"Error marking attendance: {e}")
    finally:
        conn.close()

def get_attendance_for_student(idno):
    conn = get_db()
    cursor = conn.cursor()
    try:
        cursor.execute("SELECT * FROM attendance WHERE idno = ?", (idno,))
        attendance = cursor.fetchall()
        return attendance
    finally:
        conn.close()

def get_user(idno: str) -> object:
    return get_student_by_id(idno)
