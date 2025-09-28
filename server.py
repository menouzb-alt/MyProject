# server.py
from flask import Flask, send_from_directory, request, abort, jsonify
import os
from datetime import datetime

app = Flask(__name__)

DATA_DIR = "downloadid"
os.makedirs(DATA_DIR, exist_ok=True)

ADMIN_TOKEN = os.environ.get("ADMIN_TOKEN", "changeme_admin_token")

# ==========================
# Har safar bot ishga tushganda 1 ta yangi fayl yaratish
# ==========================
def create_new_files():
    existing_ids = [f for f in os.listdir(DATA_DIR) if f.startswith("ID-") and f.endswith(".txt")]
    idx = 1
    if existing_ids:
        max_idx = max(int(f.split("-")[1].split(".")[0]) for f in existing_ids)
        idx = max_idx + 1

    id_file = os.path.join(DATA_DIR, f"ID-{idx}.txt")
    ip_file = os.path.join(DATA_DIR, f"IP-{idx}.txt")

    open(id_file, "a", encoding="utf-8").close()
    open(ip_file, "a", encoding="utf-8").close()

    print(f"[START] Using files: {os.path.basename(id_file)}, {os.path.basename(ip_file)}")
    return id_file, ip_file

ID_FILE, IP_FILE = create_new_files()

# ==========================
# Helper funksiyalar
# ==========================
def get_remote_ip():
    xff = request.headers.get("X-Forwarded-For", "")
    if xff:
        first = xff.split(",")[0].strip()
        if first:
            return first
    return request.remote_addr or "unknown"

def load_existing_ids():
    if not os.path.exists(ID_FILE):
        return set()
    with open(ID_FILE, "r", encoding="utf-8") as f:
        return set(line.strip().split(",")[0] for line in f if line.strip())

def load_existing_ips():
    if not os.path.exists(IP_FILE):
        return set()
    with open(IP_FILE, "r", encoding="utf-8") as f:
        return set(line.strip().split(",")[1] if "," in line else line.strip() for line in f if line.strip())

# ==========================
# API endpoint: save_id
# ==========================
@app.route("/save_id", methods=["POST"])
def save_id():
    user_id = request.form.get("user_id", "").strip()

    if not user_id.isdigit() or len(user_id) < 5 or not (user_id.startswith("139") or user_id.startswith("140")):
        return "Noto'g'ri format! ID 139 yoki 140 bilan boshlanishi kerak.", 400

    remote_ip = get_remote_ip()
    existing_ids = load_existing_ids()
    existing_ips = load_existing_ips()

    if user_id in existing_ids:
        return "Siz oldin qatnashgansiz! (ID takror)", 403
    if remote_ip in existing_ips:
        return "Siz oldin qatnashgansiz! (IP takror)", 403

    ts = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    line = f"{user_id},{remote_ip},{ts}\n"

    try:
        with open(ID_FILE, "a", encoding="utf-8") as f:
            f.write(line)
        with open(IP_FILE, "a", encoding="utf-8") as f:
            f.write(f"{user_id},{remote_ip},{ts}\n")
    except Exception as e:
        print("Faylga yozishda xatolik:", e)
        return "Server error", 500

    print(f"[SAVE] {user_id} from {remote_ip} at {ts}")
    return "OK", 200

# ==========================
# Admin endpoints
# ==========================
def check_admin_token():
    token = request.headers.get("X-Admin-Token") or request.args.get("token")
    if not token or token != ADMIN_TOKEN:
        abort(401)

@app.route("/admin/status", methods=["GET"])
def admin_status():
    check_admin_token()
    ids = load_existing_ids()
    ips = load_existing_ips()
    return jsonify({
        "ids_count": len(ids),
        "ips_count": len(ips),
        "ids_sample": list(ids)[:20],
        "current_files": {"id_file": os.path.basename(ID_FILE), "ip_file": os.path.basename(IP_FILE)}
    })

@app.route("/admin/clear_ids", methods=["POST"])
def admin_clear_ids():
    check_admin_token()
    open(ID_FILE, "w", encoding="utf-8").close()
    return "IDs cleared", 200

@app.route("/admin/clear_ips", methods=["POST"])
def admin_clear_ips():
    check_admin_token()
    open(IP_FILE, "w", encoding="utf-8").close()
    return "IPs cleared", 200

# ==========================
# Download endpoints
# ==========================
@app.route("/downloadid/id")
def download_id_current():
    return send_from_directory(DATA_DIR, os.path.basename(ID_FILE), as_attachment=True)

@app.route("/downloadid/ip")
def download_ip_current():
    return send_from_directory(DATA_DIR, os.path.basename(IP_FILE), as_attachment=True)

# ==========================
# Mini app route
# ==========================
@app.route("/miniapp")
def miniapp():
    return send_from_directory("miniapp", "index.html")

# ==========================
# Ngrok warningni o‘chirish
# ==========================
@app.after_request
def skip_ngrok_warning(response):
    response.headers["ngrok-skip-browser-warning"] = "true"
    return response

# ==========================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
