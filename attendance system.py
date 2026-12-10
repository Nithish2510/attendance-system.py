import sqlite3
import ipaddress
import socket
from datetime import datetime
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)
DB_NAME = "college_attendance.db"

# ==========================================
# CONFIGURATION: COLLEGE WI-FI NETWORK
# ==========================================
def get_host_network():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        network = ipaddress.IPv4Network(f"{local_ip}/24", strict=False)
        return str(network), local_ip
    except Exception:
        return "127.0.0.0/24", "127.0.0.1"

COLLEGE_SUBNET, SERVER_IP = get_host_network()
MIN_HOURS_REQUIRED = 0.01  # Set to e.g. 6.0 for 6 hours in real deployment

# ==========================================
# DATABASE SETUP (WITH DEVICE BINDING)
# ==========================================
def init_db():
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            roll_no TEXT NOT NULL,
            student_name TEXT NOT NULL,
            device_id TEXT NOT NULL,
            date TEXT NOT NULL,
            college_subnet TEXT NOT NULL,
            student_ip TEXT NOT NULL,
            get_in_time TEXT NOT NULL,
            get_out_time TEXT,
            duration_minutes REAL,
            status TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()

# ==========================================
# IP VALIDATION LOGIC
# ==========================================
def is_same_college_wifi(student_ip_str, college_subnet_str):
    try:
        student_ip = ipaddress.IPv4Address(student_ip_str)
        college_net = ipaddress.IPv4Network(college_subnet_str, strict=False)
        return student_ip in college_net
    except ValueError:
        return False

def get_client_ip():
    if request.headers.get("X-Forwarded-For"):
        return request.headers.get("X-Forwarded-For").split(",")[0].strip()
    return request.remote_addr

# ==========================================
# FRONTEND DASHBOARD (WITH DEVICE FINGERPRINT)
# ==========================================
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Anti-Proxy Wi-Fi Attendance System</title>
    <style>
        * { box-sizing: border-box; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
        body { background: #0f172a; color: #f8fafc; margin: 0; padding: 20px; }
        .container { max-width: 1020px; margin: auto; }
        .header { background: linear-gradient(135deg, #1e293b, #0f172a); border: 1px solid #334155; padding: 20px; border-radius: 12px; margin-bottom: 20px; }
        .header h1 { margin: 0 0 8px 0; color: #38bdf8; font-size: 24px; }
        .network-badge { display: inline-block; background: #1e3a8a; color: #93c5fd; padding: 6px 12px; border-radius: 6px; font-size: 13px; margin: 6px 6px 0 0; font-family: monospace; }
        .device-badge { display: inline-block; background: #312e81; color: #c7d2fe; padding: 6px 12px; border-radius: 6px; font-size: 13px; margin-top: 6px; font-family: monospace; }
        .card { background: #1e293b; border: 1px solid #334155; padding: 20px; border-radius: 12px; margin-bottom: 20px; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 15px; }
        label { display: block; font-size: 13px; color: #94a3b8; margin-bottom: 5px; }
        input { width: 100%; padding: 10px; border-radius: 8px; border: 1px solid #475569; background: #0f172a; color: #fff; font-size: 14px; }
        .btn-group { display: flex; gap: 12px; margin-top: 18px; flex-wrap: wrap; }
        button { padding: 12px 20px; border: none; border-radius: 8px; font-weight: bold; cursor: pointer; font-size: 14px; transition: 0.2s; }
        .btn-in { background: #10b981; color: #064e3b; }
        .btn-in:hover { background: #34d399; }
        .btn-out { background: #f59e0b; color: #451a03; }
        .btn-out:hover { background: #fbbf24; }
        .alert { padding: 12px 15px; border-radius: 8px; margin-top: 15px; display: none; font-size: 14px; }
        .alert-success { background: #064e3b; border: 1px solid #10b981; color: #a7f3d0; }
        .alert-error { background: #7f1d1d; border: 1px solid #ef4444; color: #fecaca; }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 14px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #334155; }
        th { color: #38bdf8; background: #0f172a; }
        .badge-present { background: #065f46; color: #6ee7b7; padding: 4px 8px; border-radius: 4px; font-size: 12px; }
        .badge-completed { background: #1d4ed8; color: #bfdbfe; padding: 4px 8px; border-radius: 4px; font-size: 12px; }
        .note { font-size: 12px; color: #94a3b8; margin-top: 6px; }
    </style>
</head>
<body>
<div class="container">
    <div class="header">
        <h1>Anti-Proxy College Wi-Fi Attendance Portal</h1>
        <div>Verifies College Wi-Fi Subnet + Locks 1 Mobile Device per Student Roll Number</div>
        <div>
            <span class="network-badge">College Subnet: {{ college_subnet }}</span>
            <span class="network-badge">Mobile IP: {{ client_ip }}</span>
            <span class="device-badge" id="deviceDisplay">Device ID: Generating...</span>
        </div>
    </div>

    <div class="card">
        <h3 style="margin-top:0; color:#e2e8f0;">Student Check-In / Check-Out</h3>
        <div class="grid">
            <div>
                <label>Register / Roll Number</label>
                <input type="text" id="roll_no" placeholder="e.g., 21BM045" required>
            </div>
            <div>
                <label>Student Name</label>
                <input type="text" id="student_name" placeholder="e.g., Nithish Kumar" required>
            </div>
            <div>
                <label>Mobile IP (Auto-Detected or Simulate)</label>
                <input type="text" id="custom_ip" value="{{ client_ip }}">
                <div class="note">Try entering a second Roll No from this same browser to test Proxy Block.</div>
            </div>
        </div>

        <div class="btn-group">
            <button class="btn-in" onclick="markAttendance('IN')">GET IN (Mark Present)</button>
            <button class="btn-out" onclick="markAttendance('OUT')">GET OUT (Calculate Duration)</button>
        </div>

        <div id="alertBox" class="alert"></div>
    </div>

    <div class="card">
        <h3 style="margin-top:0; color:#e2e8f0;">Today's Live Attendance Log</h3>
        <div style="overflow-x:auto;">
            <table>
                <thead>
                    <tr>
                        <th>Roll No</th>
                        <th>Name</th>
                        <th>Bound Device ID</th>
                        <th>Student IP</th>
                        <th>Get In</th>
                        <th>Get Out</th>
                        <th>Duration</th>
                        <th>Status</th>
                    </tr>
                </thead>
                <tbody id="logBody"></tbody>
            </table>
        </div>
    </div>
</div>

<script>
    // Generates and persists a unique Device Fingerprint ID for this mobile browser
    function getDeviceId() {
        let savedId = localStorage.getItem('college_bound_device_id');
        if (!savedId) {
            const rawSpecs = [
                navigator.userAgent,
                screen.width + 'x' + screen.height,
                Intl.DateTimeFormat().resolvedOptions().timeZone,
                navigator.hardwareConcurrency || 'unknown'
            ].join('|');

            let hash = 0;
            for (let i = 0; i < rawSpecs.length; i++) {
                hash = ((hash << 5) - hash) + rawSpecs.charCodeAt(i);
                hash |= 0;
            }
            const randomPart = Math.random().toString(36).substring(2, 8).toUpperCase();
            savedId = 'DEV-' + Math.abs(hash).toString(16).toUpperCase() + '-' + randomPart;
            localStorage.setItem('college_bound_device_id', savedId);
        }
        return savedId;
    }

    const DEVICE_ID = getDeviceId();
    document.getElementById('deviceDisplay').innerText = 'Device ID: ' + DEVICE_ID;

    async function markAttendance(action) {
        const roll_no = document.getElementById('roll_no').value.trim();
        const student_name = document.getElementById('student_name').value.trim();
        const mobile_ip = document.getElementById('custom_ip').value.trim();

        if (!roll_no || (action === 'IN' && !student_name)) {
            showAlert("Please enter Roll Number and Student Name.", false);
            return;
        }

        const endpoint = action === 'IN' ? '/api/get-in' : '/api/get-out';
        const res = await fetch(endpoint, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                roll_no,
                student_name,
                mobile_ip,
                device_id: DEVICE_ID
            })
        });

        const data = await res.json();
        showAlert(data.message, res.ok);
        loadLogs();
    }

    function showAlert(msg, isSuccess) {
        const box = document.getElementById('alertBox');
        box.style.display = 'block';
        box.className = 'alert ' + (isSuccess ? 'alert-success' : 'alert-error');
        box.innerText = msg;
    }

    async function loadLogs() {
        const res = await fetch('/api/logs');
        const rows = await res.json();
        const tbody = document.getElementById('logBody');
        tbody.innerHTML = rows.map(r => `
            <tr>
                <td><strong>${r.roll_no}</strong></td>
                <td>${r.student_name}</td>
                <td><code>${r.device_id}</code></td>
                <td><code>${r.student_ip}</code></td>
                <td>${r.get_in_time}</td>
                <td>${r.get_out_time || '--'}</td>
                <td>${r.duration_minutes !== null ? r.duration_minutes + ' mins' : 'Active'}</td>
                <td><span class="${r.get_out_time ? 'badge-completed' : 'badge-present'}">${r.status}</span></td>
            </tr>
        `).join('');
    }

    loadLogs();
</script>
</body>
</html>
"""

# ==========================================
# API ROUTES WITH ANTI-PROXY DEVICE LOCK
# ==========================================
@app.route("/")
def index():
    client_ip = get_client_ip()
    return render_template_string(
        HTML_TEMPLATE,
        college_subnet=COLLEGE_SUBNET,
        client_ip=client_ip
    )

@app.route("/api/get-in", methods=["POST"])
def get_in():
    data = request.json
    roll_no = data.get("roll_no", "").upper()
    student_name = data.get("student_name", "")
    student_ip = data.get("mobile_ip") or get_client_ip()
    device_id = data.get("device_id", "").strip()

    if not device_id:
        return jsonify({"message": "ACCESS DENIED: Missing mobile device fingerprint."}), 400

    # 1. Verify College Wi-Fi Subnet Match
    if not is_same_college_wifi(student_ip, COLLEGE_SUBNET):
        return jsonify({
            "message": f"ACCESS DENIED: Your IP ({student_ip}) is NOT on College Wi-Fi ({COLLEGE_SUBNET})."
        }), 403

    today = datetime.now().strftime("%Y-%m-%d")
    now_time = datetime.now().strftime("%H:%M:%S")

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # 2. ANTI-PROXY CHECK: Has this phone already been used by ANOTHER Roll No today?
    cursor.execute(
        "SELECT roll_no, student_name FROM attendance WHERE device_id = ? AND date = ? AND roll_no != ?",
        (device_id, today, roll_no)
    )
    other_student = cursor.fetchone()
    if other_student:
        conn.close()
        return jsonify({
            "message": f"PROXY BLOCKED: This device ({device_id}) is already bound to {other_student[1]} ({other_student[0]}) today. One phone cannot mark attendance for multiple students."
        }), 403

    # 3. Check if Roll No already checked in
    cursor.execute(
        "SELECT id FROM attendance WHERE roll_no = ? AND date = ? AND get_out_time IS NULL",
        (roll_no, today)
    )
    if cursor.fetchone():
        conn.close()
        return jsonify({"message": f"Roll No {roll_no} is already checked IN!"}), 400

    cursor.execute("""
        INSERT INTO attendance (roll_no, student_name, device_id, date, college_subnet, student_ip, get_in_time, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (roll_no, student_name, device_id, today, COLLEGE_SUBNET, student_ip, now_time, "PRESENT (IN)"))
    conn.commit()
    conn.close()

    return jsonify({
        "message": f"GET-IN SUCCESS: {student_name} ({roll_no}) marked PRESENT at {now_time} | Device Bound: {device_id}"
    }), 200

@app.route("/api/get-out", methods=["POST"])
def get_out():
    data = request.json
    roll_no = data.get("roll_no", "").upper()
    student_ip = data.get("mobile_ip") or get_client_ip()
    device_id = data.get("device_id", "").strip()

    if not device_id:
        return jsonify({"message": "ACCESS DENIED: Missing mobile device fingerprint."}), 400

    # 1. Verify College Wi-Fi Subnet Match
    if not is_same_college_wifi(student_ip, COLLEGE_SUBNET):
        return jsonify({
            "message": f"ACCESS DENIED: Cannot Get-Out from outside College Wi-Fi ({student_ip})."
        }), 403

    today = datetime.now().strftime("%Y-%m-%d")
    now = datetime.now()
    out_time_str = now.strftime("%H:%M:%S")

    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # 2. ANTI-PROXY CHECK: Block if this device belongs to a different student today
    cursor.execute(
        "SELECT roll_no, student_name FROM attendance WHERE device_id = ? AND date = ? AND roll_no != ?",
        (device_id, today, roll_no)
    )
    other_student = cursor.fetchone()
    if other_student:
        conn.close()
        return jsonify({
            "message": f"PROXY BLOCKED: This phone is locked to {other_student[1]} ({other_student[0]}) today."
        }), 403

    # 3. Verify Roll No has an active check-in AND match the exact Get-In Device ID
    cursor.execute("""
        SELECT id, student_name, get_in_time, device_id FROM attendance
        WHERE roll_no = ? AND date = ? AND get_out_time IS NULL
    """, (roll_no, today))
    record = cursor.fetchone()

    if not record:
        conn.close()
        return jsonify({"message": f"No active Get-In record found today for {roll_no}."}), 404

    record_id, student_name, in_time_str, registered_device_id = record

    if registered_device_id != device_id:
        conn.close()
        return jsonify({
            "message": f"PROXY BLOCKED: Roll No {roll_no} checked IN with device {registered_device_id}. You must Get-Out using the exact same phone."
        }), 403

    in_dt = datetime.strptime(f"{today} {in_time_str}", "%Y-%m-%d %H:%M:%S")
    duration_mins = round((now - in_dt).total_seconds() / 60, 2)
    hours_spent = duration_mins / 60.0
    final_status = "PRESENT (COMPLETED)" if hours_spent >= MIN_HOURS_REQUIRED else "SHORT ATTENDANCE"

    cursor.execute("""
        UPDATE attendance
        SET get_out_time = ?, duration_minutes = ?, status = ?
        WHERE id = ?
    """, (out_time_str, duration_mins, final_status, record_id))
    conn.commit()
    conn.close()

    return jsonify({
        "message": f"GET-OUT SUCCESS: {student_name} exited at {out_time_str}. Total Duration: {duration_mins} mins ({final_status})."
    }), 200

@app.route("/api/logs", methods=["GET"])
def get_logs():
    today = datetime.now().strftime("%Y-%m-%d")
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM attendance WHERE date = ? ORDER BY id DESC", (today,))
    rows = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(rows)

if __name__ == "__main__":
    init_db()
    print(f"College Wi-Fi Subnet Detected: {COLLEGE_SUBNET}")
    print(f"Open on PC: http://127.0.0.1:5000")
    print(f"Open on Mobile (Same Wi-Fi): http://{SERVER_IP}:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)
