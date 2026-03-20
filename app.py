import os
import sys
import json
import time
import uuid
import pandas as pd

# Set environment variables to limit OpenBLAS threads to prevent memory allocation errors
os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"

from flask import Flask, request, jsonify, send_file, render_template, send_from_directory
from werkzeug.utils import secure_filename

# ── make sure sibling modules resolve even when invoked from another cwd
sys.path.insert(0, os.path.dirname(__file__))

from invoice_pipeline import process_invoice
from visualizations import generate_plots
from report_generator import generate_report

# ─────────────────────────── app setup ───────────────────────────
BASE_DIR   = os.path.dirname(__file__)
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
PLOTS_DIR  = os.path.join(BASE_DIR, "static", "plots")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(PLOTS_DIR,  exist_ok=True)

app = Flask(__name__, template_folder="templates", static_folder="static")
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024   # 50 MB

ALLOWED = {"png", "jpg", "jpeg"}

# in-memory store for the current session results
SESSION_RESULTS = []

# ─────────────────────────── helpers ─────────────────────────────
def allowed(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED


def clean_result(r, filename):
    """Flatten the nested dict returned by process_invoice for JSON/CSV."""

    line_items = r.get("line_items", [])

    row = {
        "file_name": filename,
        "invoice_number": r.get("invoice_number") or "—",
        "date": r.get("date") or "—",
        "vendor": r.get("vendor") or "—",
        "amount": r.get("amount") or "—",
        "line_items": json.dumps(line_items) if line_items else "[]",
        "date_check": r.get("date_check") or "—",
        "amount_check": r.get("amount_check") or "—",
        "duplicate_fuzzy": r.get("duplicate_fuzzy", False),  # <-- Updated Key
        "is_valid": r.get("is_valid", False),
        "is_anomaly": r.get("is_anomaly", False),
        "anomaly_reason": r.get("anomaly_reason") or "—",
        "z_score": r.get("z_score", "—")                     # <-- Added Key
    }

    return row


# ─────────────────────────── routes ──────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/process", methods=["POST"])
def process():
    files = request.files.getlist("invoices")
    if not files or all(f.filename == "" for f in files):
        return jsonify({"error": "No files provided"}), 400

    results = []
    errors  = []

    for f in files:
        if not allowed(f.filename):
            errors.append(f"{f.filename}: not a supported image type")
            continue

        safe_name = f"{uuid.uuid4().hex}_{secure_filename(f.filename)}"
        save_path = os.path.join(UPLOAD_DIR, safe_name)
        f.save(save_path)

        try:
            raw = process_invoice(save_path, save_to_db=True)
            row = clean_result(raw, f.filename)
            results.append(row)
        except Exception as e:
            errors.append(f"{f.filename}: {str(e)}")
        finally:
            try:
                os.remove(save_path)
            except Exception:
                pass

    # store for CSV / report later
    global SESSION_RESULTS
    SESSION_RESULTS = results

    return jsonify({"results": results, "errors": errors})


@app.route("/api/download-csv")
def download_csv():
    global SESSION_RESULTS
    if not SESSION_RESULTS:
        # fall back to the database file
        db = os.path.join(BASE_DIR, "invoice_database.csv")
        if os.path.exists(db):
            return send_file(db, as_attachment=True, download_name="invoice_results.csv")
        return jsonify({"error": "No results yet"}), 404

    df   = pd.DataFrame(SESSION_RESULTS)
    path = os.path.join(BASE_DIR, "static", "session_results.csv")
    df.to_csv(path, index=False)
    return send_file(path, as_attachment=True, download_name="invoice_results.csv")


@app.route("/api/report")
def report():
    global SESSION_RESULTS
    # regenerate plots from latest session + database
    db_path = os.path.join(BASE_DIR, "invoice_database.csv")
    db_df   = pd.read_csv(db_path) if os.path.exists(db_path) else pd.DataFrame()

    session_df = pd.DataFrame(SESSION_RESULTS) if SESSION_RESULTS else pd.DataFrame()
    generate_plots(db_df, session_df, PLOTS_DIR)

    html = generate_report(db_df, session_df, SESSION_RESULTS)
    report_path = os.path.join(BASE_DIR, "static", "technical_report.html")
    with open(report_path, "w", encoding="utf-8") as fh:
        fh.write(html)

    return send_file(report_path, as_attachment=False, mimetype="text/html",
                     download_name="technical_report.html")


@app.route("/api/download-report")
def download_report():
    report_path = os.path.join(BASE_DIR, "static", "technical_report.html")
    if not os.path.exists(report_path):
        # trigger generation first
        return report()
    return send_file(report_path, as_attachment=True, download_name="technical_report.html")


@app.route("/api/print-structure", methods=["POST"])
def print_structure():
    data = request.get_json() or {}
    filename = data.get("filename")
    if not filename:
        return jsonify({"error": "No filename provided"}), 400

    global SESSION_RESULTS
    
    if SESSION_RESULTS:
        df = pd.DataFrame(SESSION_RESULTS)
    else:
        db = os.path.join(BASE_DIR, "invoice_database.csv")
        if os.path.exists(db):
            df = pd.read_csv(db)
        else:
            return jsonify({"error": "No results available"}), 404

    print(f"\n{'='*50}")
    print(f"DATAFRAME STRUCTURE FOR: {filename}")
    print(f"{'='*50}\n")
    print("--- DataFrame Info ---")
    df.info()
    print("\n--- DataFrame Head ---")
    print(df.head())
    print(f"\n{'='*50}\n")
    
    return jsonify({"success": True})


@app.route("/static/plots/<path:name>")
def serve_plot(name):
    return send_from_directory(PLOTS_DIR, name)


# ─────────────────────────── run ─────────────────────────────────
if __name__ == "__main__":
    app.run(debug=False, port=5000)
