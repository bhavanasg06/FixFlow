
import os
import re
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

DB_PATH = os.getenv("DATABASE_PATH", "fixflow.db")

categories = {
    "Plumbing": [
        "tap", "pipe", "leak", "leaking", "water",
        "drain", "toilet", "sink", "flush", "washbasin"
    ],
    "Electrical": [
        "fan", "light", "switch", "socket",
        "power", "wire", "geyser", "wiring"
    ],
    "Carpentry": [
        "door", "window", "lock", "handle",
        "wood", "wardrobe", "hinge"
    ],
    "Cleaning": [
        "garbage", "dirty", "dust", "waste"
    ],
    "Structural": [
        "wall", "crack", "ceiling", "roof",
        "floor", "tile"
    ]
}

visit_charges = {
    "Plumbing": 300,
    "Electrical": 350,
    "Carpentry": 400,
    "Cleaning": 200,
    "Structural": 500,
    "General": 300
}

urgent_words = [
    "fire", "gas leak", "electric shock",
    "sparking", "exposed wire", "flooding",
    "burst pipe", "smoke", "ceiling collapse",
    "burning smell"
]


# Database

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tenant TEXT NOT NULL,
            flat TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            priority TEXT NOT NULL,
            status TEXT DEFAULT 'Pending',
            scheduled_date TEXT DEFAULT '',
            created_at TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


# Complaint processing

def get_category(text):
    text = text.lower()

    for category, words in categories.items():
        for word in words:
            pattern = r"\b" + re.escape(word) + r"s?\b"

            if re.search(pattern, text):
                return category

    return "General"


def get_priority(text):
    text = text.lower()

    for word in urgent_words:
        if word in text:
            return "Urgent"

    medium_words = [
        "broken", "not working", "blocked",
        "leaking", "no water"
    ]

    for word in medium_words:
        if word in text:
            return "Medium"

    return "Normal"


def parse_complaints(text):
    parts = re.split(
        r"[.;,\n]+|\band also\b|\band\b|\balso\b",
        text,
        flags=re.IGNORECASE
    )

    complaints = []

    for part in parts:
        description = part.strip()

        if len(description) < 3:
            continue

        description = description[0].upper() + description[1:]

        complaints.append({
            "description": description,
            "category": get_category(description),
            "priority": get_priority(description)
        })

    return complaints


# Website routes

@app.route("/")
def home():
    return render_template("index.html")


@app.route("/tenant")
def tenant():
    return render_template("tenant.html")


@app.route("/landlord")
def landlord():
    return render_template("landlord.html")


# Preview complaints before submission

@app.route("/api/parse", methods=["POST"])
def parse():
    data = request.get_json(silent=True) or {}
    text = str(data.get("text", "")).strip()

    if not text:
        return jsonify({
            "error": "No complaint provided"
        }), 400

    complaints = parse_complaints(text)

    return jsonify({
        "complaints": complaints
    })


# Save complaints

@app.route("/api/complaints", methods=["POST"])
def create_complaints():
    data = request.get_json(silent=True) or {}

    tenant = str(data.get("tenant", "")).strip()
    flat = str(data.get("flat", "")).strip()
    text = str(data.get("text", "")).strip()

    if not tenant or not flat or not text:
        return jsonify({
            "error": "Name, flat number and complaint are required"
        }), 400

    complaints = parse_complaints(text)

    if not complaints:
        return jsonify({
            "error": "No valid complaints found"
        }), 400

    conn = get_db()

    for complaint in complaints:
        conn.execute("""
            INSERT INTO complaints
            (
                tenant,
                flat,
                description,
                category,
                priority,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            tenant,
            flat,
            complaint["description"],
            complaint["category"],
            complaint["priority"],
            "Pending",
            datetime.now().isoformat(timespec="seconds")
        ))

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Complaints submitted successfully",
        "count": len(complaints)
    }), 201


# Retrieve and filter complaints

@app.route("/api/complaints", methods=["GET"])
def list_complaints():
    flat = request.args.get("flat")
    status = request.args.get("status")
    category = request.args.get("category")
    priority = request.args.get("priority")

    query = "SELECT * FROM complaints WHERE 1=1"
    params = []

    if flat:
        query += " AND flat = ?"
        params.append(flat)

    if status:
        query += " AND status = ?"
        params.append(status)

    if category:
        query += " AND category = ?"
        params.append(category)

    if priority:
        query += " AND priority = ?"
        params.append(priority)

    query += " ORDER BY id DESC"

    conn = get_db()

    rows = conn.execute(query, params).fetchall()

    conn.close()

    complaints = [dict(row) for row in rows]

    return jsonify(complaints)


# Landlord dashboard statistics

@app.route("/api/dashboard")
def dashboard():
    conn = get_db()

    rows = conn.execute("""
        SELECT * FROM complaints
    """).fetchall()

    conn.close()

    total = len(rows)

    pending = sum(
        row["status"] == "Pending"
        for row in rows
    )

    scheduled = sum(
        row["status"] == "Scheduled"
        for row in rows
    )

    resolved = sum(
        row["status"] == "Resolved"
        for row in rows
    )

    urgent = sum(
        row["priority"] == "Urgent"
        and row["status"] != "Resolved"
        for row in rows
    )

    return jsonify({
        "total": total,
        "pending": pending,
        "scheduled": scheduled,
        "resolved": resolved,
        "urgent": urgent
    })


# Smart repair batching

@app.route("/api/batches")
def repair_batches():
    conn = get_db()

    rows = conn.execute("""
        SELECT * FROM complaints
        WHERE status = 'Pending'
        AND priority != 'Urgent'
    """).fetchall()

    conn.close()

    groups = {}

    for row in rows:
        category = row["category"]

        if category not in groups:
            groups[category] = []

        groups[category].append(dict(row))

    batches = []

    for category, complaints in groups.items():

        # Only group two or more complaints
        if len(complaints) < 2:
            continue

        charge = visit_charges.get(category, 300)

        separate_cost = len(complaints) * charge
        combined_cost = charge
        savings = separate_cost - combined_cost

        flats = sorted(set(
            complaint["flat"]
            for complaint in complaints
        ))

        batches.append({
            "category": category,
            "count": len(complaints),
            "complaints": complaints,
            "flats": flats,
            "individual_cost": separate_cost,
            "combined_cost": combined_cost,
            "savings": savings
        })

    return jsonify(batches)


# Schedule repairs

@app.route("/api/schedule", methods=["POST"])
def schedule_repairs():
    data = request.get_json(silent=True) or {}

    ids = data.get("ids", [])
    date = str(data.get("date", "")).strip()

    if not isinstance(ids, list) or not ids:
        return jsonify({
            "error": "Select complaints"
        }), 400

    if any(type(i) is not int for i in ids):
        return jsonify({
            "error": "Invalid complaint IDs"
        }), 400

    try:
        scheduled = datetime.strptime(
            date, "%Y-%m-%d"
        ).date()

    except ValueError:
        return jsonify({
            "error": "Invalid date"
        }), 400

    if scheduled < datetime.now().date():
        return jsonify({
            "error": "Date cannot be in the past"
        }), 400

    conn = get_db()

    updated = 0

    for complaint_id in ids:
        result = conn.execute("""
            UPDATE complaints
            SET status = 'Scheduled',
                scheduled_date = ?
            WHERE id = ?
            AND status = 'Pending'
        """, (date, complaint_id))

        updated += result.rowcount

    conn.commit()
    conn.close()

    if updated == 0:
        return jsonify({
            "error": "No pending complaints were updated"
        }), 400

    return jsonify({
        "message": "Repair schedule updated",
        "updated": updated
    })


# Resolve a complaint

@app.route("/api/resolve/<int:complaint_id>", methods=["PATCH"])
def resolve_complaint(complaint_id):
    conn = get_db()

    result = conn.execute("""
        UPDATE complaints
        SET status = 'Resolved'
        WHERE id = ?
        AND status != 'Resolved'
    """, (complaint_id,))

    updated = result.rowcount

    conn.commit()
    conn.close()

    if not updated:
        return jsonify({
            "error": "Complaint not found or already resolved"
        }), 404

    return jsonify({
        "message": "Complaint marked as resolved"
    })


# Check whether the application is running

@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "application": "FixFlow"
    })


# Start application

init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=3000)
