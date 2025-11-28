from flask import Flask, render_template, request, jsonify
import sqlite3
from werkzeug.exceptions import HTTPException

app = Flask(__name__)

def init_database():
    conn = sqlite3.connect('industrial.db')
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS machines (
            id INTEGER PRIMARY KEY,
            name TEXT,
            status TEXT,
            last_maintenance DATE,
            production_rate INTEGER
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS production (
            id INTEGER PRIMARY KEY,
            machine_id INTEGER,
            shift TEXT,
            output INTEGER,
            date DATE
        )
    ''')
    
    cursor.execute("INSERT OR IGNORE INTO machines VALUES (1, 'CNC Machine A', 'operational', '2024-01-15', 85)")
    cursor.execute("INSERT OR IGNORE INTO machines VALUES (2, 'Assembly Line B', 'maintenance', '2024-02-20', 0)")
    cursor.execute("INSERT OR IGNORE INTO machines VALUES (3, 'Packaging Unit C', 'operational', '2024-01-30', 92)")
    
    cursor.execute("INSERT OR IGNORE INTO production VALUES (1, 1, 'A', 450, '2024-03-01')")
    cursor.execute("INSERT OR IGNORE INTO production VALUES (2, 1, 'B', 480, '2024-03-01')")
    cursor.execute("INSERT OR IGNORE INTO production VALUES (3, 3, 'A', 520, '2024-03-01')")
    
    conn.commit()
    conn.close()

@app.errorhandler(Exception)
def handle_exception(e):
    if isinstance(e, HTTPException):
        return jsonify({"success": False, "error": e.description}), e.code
    
    return jsonify({"success": False, "error": str(e)}), 500

def english_to_sql(user_input):
    text = user_input.lower()

    if "maintenance" in text:
        return "SELECT name, status, last_maintenance FROM machines WHERE status='maintenance'"

    if "underperform" in text or "underperforming" in text:
        return "SELECT name, production_rate FROM machines WHERE production_rate < 80"

    if "production" in text and "shift" in text:
        return "SELECT shift, SUM(output) AS total_output FROM production GROUP BY shift"

    if "machine" in text or "machines" in text:
        return "SELECT * FROM machines"

    return "SELECT * FROM machines LIMIT 5"

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/query', methods=['POST'])
def process_query():
    data = request.get_json(silent=True)

    if not data or "query" not in data:
        return jsonify({"success": False, "error": "No query received"})

    user_input = data["query"]
    sql_query = english_to_sql(user_input)

    try:
        conn = sqlite3.connect('industrial.db')
        cursor = conn.cursor()
        cursor.execute(sql_query)
        results = cursor.fetchall()
        columns = [description[0] for description in cursor.description]
        conn.close()

        formatted_results = [dict(zip(columns, row)) for row in results]

        return jsonify({
            "success": True,
            "sql_query": sql_query,
            "results": formatted_results,
            "explanation": f"Retrieved {len(results)} records based on your query."
        })

    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

if __name__ == '__main__':
    init_database()
    app.run(debug=False)
