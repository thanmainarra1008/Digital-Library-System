import os
from datetime import date
from flask import Flask, jsonify, request, send_from_directory
import mysql.connector
from mysql.connector import Error

app = Flask(__name__, static_folder="../frontend", static_url_path="")

def get_db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "digital_library"),
    )

def db_error():
    return jsonify({"error": "Database unavailable. Check MySQL settings and schema.sql."}), 503

@app.get("/")
def home():
    return send_from_directory(app.static_folder, "index.html")

@app.get("/api/health")
def health():
    try:
        conn = get_db()
        conn.close()
        return jsonify({"status": "ok", "database": "connected"})
    except Error:
        return db_error()

@app.get("/api/books")
def list_books():
    search = request.args.get("search", "").strip()
    try:
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT b.book_id, b.title, b.author, b.isbn, c.category_name,
                   COALESCE(SUM(CASE WHEN bc.status = 'AVAILABLE' THEN 1 ELSE 0 END), 0) AS available_copies
            FROM BOOK b
            LEFT JOIN CATEGORY c ON c.category_id = b.category_id
            LEFT JOIN BOOK_COPY bc ON bc.book_id = b.book_id
            WHERE (%s = '' OR b.title LIKE %s OR b.author LIKE %s)
            GROUP BY b.book_id, b.title, b.author, b.isbn, c.category_name
            ORDER BY b.title
        """, (search, f"%{search}%", f"%{search}%"))
        rows = cur.fetchall()
        cur.close(); conn.close()
        return jsonify({"data": rows})
    except Error:
        return db_error()

@app.get("/api/books/<int:book_id>")
def get_book(book_id):
    try:
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT b.book_id, b.title, b.author, b.isbn, c.category_name
            FROM BOOK b LEFT JOIN CATEGORY c ON c.category_id=b.category_id
            WHERE b.book_id=%s
        """, (book_id,))
        row = cur.fetchone()
        cur.close(); conn.close()
        if not row:
            return jsonify({"error": "Book not found"}), 404
        return jsonify(row)
    except Error:
        return db_error()

@app.post("/api/books")
def add_book():
    data = request.get_json(silent=True) or {}
    title = str(data.get("title", "")).strip()
    author = str(data.get("author", "")).strip()
    isbn = str(data.get("isbn", "")).strip()
    category_id = data.get("category_id")
    copies = data.get("copies", 1)
    if not title or not author or not isinstance(copies, int) or copies < 1:
        return jsonify({"error": "title, author and copies (positive integer) are required"}), 400
    try:
        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO BOOK (title, author, isbn, category_id) VALUES (%s,%s,%s,%s)",
                    (title, author, isbn or None, category_id))
        book_id = cur.lastrowid
        for _ in range(copies):
            cur.execute("INSERT INTO BOOK_COPY (book_id, status) VALUES (%s,'AVAILABLE')", (book_id,))
        conn.commit()
        cur.close(); conn.close()
        return jsonify({"message": "Book added", "book_id": book_id}), 201
    except Error:
        return db_error()

@app.post("/api/loans")
def borrow_book():
    data = request.get_json(silent=True) or {}
    member_id, book_id = data.get("member_id"), data.get("book_id")
    if not isinstance(member_id, int) or not isinstance(book_id, int):
        return jsonify({"error": "member_id and book_id must be integers"}), 400
    try:
        conn = get_db()
        conn.start_transaction()
        cur = conn.cursor(dictionary=True)
        cur.execute("""
            SELECT copy_id FROM BOOK_COPY
            WHERE book_id=%s AND status='AVAILABLE'
            LIMIT 1 FOR UPDATE
        """, (book_id,))
        copy = cur.fetchone()
        if not copy:
            conn.rollback(); cur.close(); conn.close()
            return jsonify({"error": "No available copies"}), 409
        cur.execute("SELECT member_id FROM MEMBER WHERE member_id=%s", (member_id,))
        if not cur.fetchone():
            conn.rollback(); cur.close(); conn.close()
            return jsonify({"error": "Member not found"}), 404
        cur.execute("""
            INSERT INTO LOAN (member_id, copy_id, issue_date, due_date, status)
            VALUES (%s,%s,%s,DATE_ADD(%s, INTERVAL 14 DAY),'ACTIVE')
        """, (member_id, copy["copy_id"], date.today(), date.today()))
        loan_id = cur.lastrowid
        cur.execute("UPDATE BOOK_COPY SET status='ISSUED' WHERE copy_id=%s", (copy["copy_id"],))
        conn.commit()
        cur.close(); conn.close()
        return jsonify({"message": "Book borrowed", "loan_id": loan_id}), 201
    except Error:
        try: conn.rollback()
        except Exception: pass
        return db_error()

@app.patch("/api/loans/<int:loan_id>/return")
def return_book(loan_id):
    try:
        conn = get_db()
        conn.start_transaction()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT copy_id, status FROM LOAN WHERE loan_id=%s FOR UPDATE", (loan_id,))
        loan = cur.fetchone()
        if not loan:
            conn.rollback(); cur.close(); conn.close()
            return jsonify({"error": "Loan not found"}), 404
        if loan["status"] == "RETURNED":
            conn.rollback(); cur.close(); conn.close()
            return jsonify({"error": "Loan already returned"}), 409
        cur.execute("UPDATE LOAN SET status='RETURNED', return_date=%s WHERE loan_id=%s",
                    (date.today(), loan_id))
        cur.execute("UPDATE BOOK_COPY SET status='AVAILABLE' WHERE copy_id=%s", (loan["copy_id"],))
        conn.commit()
        cur.close(); conn.close()
        return jsonify({"message": "Book returned"})
    except Error:
        try: conn.rollback()
        except Exception: pass
        return db_error()

if __name__ == "__main__":
    app.run(debug=True)
