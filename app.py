from flask import Flask, render_template, request, redirect, url_for, flash, send_file
import sqlite3
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path
from datetime import datetime
from io import BytesIO
import csv

app = Flask(__name__)
app.secret_key = "change-this-secret-key"
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "orders.db"
UPLOAD_DIR = BASE_DIR / "uploads"
CHART_DIR = BASE_DIR / "static" / "charts"
UPLOAD_DIR.mkdir(exist_ok=True)
CHART_DIR.mkdir(parents=True, exist_ok=True)

REQUIRED_COLUMNS = ["order_date", "order_time", "dish_name", "quantity"]

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_date TEXT NOT NULL,
                order_time TEXT NOT NULL,
                dish_name TEXT NOT NULL,
                quantity INTEGER NOT NULL CHECK(quantity > 0)
            )
        """)

def seed_sample_data():
    with get_connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        if count:
            return
        sample = [
            ("2026-10-01", "08:30", "Idli", 2),
            ("2026-10-01", "09:15", "Dosa", 1),
            ("2026-10-01", "12:10", "Veg Meals", 2),
            ("2026-10-01", "12:35", "Chicken Biryani", 3),
            ("2026-10-01", "13:05", "Veg Meals", 1),
            ("2026-10-01", "13:25", "Chicken Biryani", 2),
            ("2026-10-01", "18:15", "Parotta", 2),
            ("2026-10-01", "19:00", "Chicken Biryani", 2),
            ("2026-10-01", "19:20", "Fried Rice", 1),
            ("2026-10-02", "08:45", "Pongal", 2),
            ("2026-10-02", "12:00", "Chicken Biryani", 4),
            ("2026-10-02", "12:40", "Veg Meals", 2),
            ("2026-10-02", "13:15", "Fried Rice", 2),
            ("2026-10-02", "17:50", "Puffs", 3),
            ("2026-10-02", "18:30", "Parotta", 2),
            ("2026-10-02", "19:10", "Chicken Biryani", 3),
            ("2026-10-03", "09:00", "Dosa", 2),
            ("2026-10-03", "11:55", "Chicken Biryani", 2),
            ("2026-10-03", "12:25", "Veg Meals", 3),
            ("2026-10-03", "13:10", "Chicken Biryani", 2),
            ("2026-10-03", "18:05", "Fried Rice", 2),
            ("2026-10-03", "19:30", "Parotta", 3),
            ("2026-10-03", "20:00", "Chicken Biryani", 1),
        ]
        conn.executemany(
            "INSERT INTO orders(order_date, order_time, dish_name, quantity) VALUES (?, ?, ?, ?)",
            sample
        )

def load_orders():
    with get_connection() as conn:
        df = pd.read_sql_query(
            "SELECT id, order_date, order_time, dish_name, quantity FROM orders ORDER BY order_date, order_time",
            conn
        )
    if not df.empty:
        df["order_datetime"] = pd.to_datetime(
            df["order_date"].astype(str) + " " + df["order_time"].astype(str),
            errors="coerce"
        )
        df["hour"] = df["order_datetime"].dt.hour
        df["time_period"] = df["hour"].apply(period_for_hour)
        df["dish_name"] = df["dish_name"].astype(str).str.strip()
        df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
        df = df.dropna(subset=["order_datetime", "dish_name", "quantity"])
        df = df[(df["dish_name"] != "") & (df["quantity"] > 0)]
    return df

def period_for_hour(hour):
    if 5 <= hour < 12:
        return "Morning"
    if 12 <= hour < 17:
        return "Afternoon"
    if 17 <= hour < 21:
        return "Evening"
    return "Night"

def make_charts(df):
    chart_paths = {}
    if df.empty:
        return chart_paths

    # Orders by hour
    hourly = df.groupby("hour").size().reindex(range(24), fill_value=0)
    plt.figure(figsize=(9, 4))
    hourly.plot(kind="bar")
    plt.title("Number of Orders by Hour")
    plt.xlabel("Hour of Day")
    plt.ylabel("Number of Orders")
    plt.tight_layout()
    plt.savefig(CHART_DIR / "hourly_orders.png", dpi=130)
    plt.close()
    chart_paths["hourly"] = "charts/hourly_orders.png"

    # Orders by period
    period_order = ["Morning", "Afternoon", "Evening", "Night"]
    period_counts = df["time_period"].value_counts().reindex(period_order, fill_value=0)
    plt.figure(figsize=(7, 4))
    period_counts.plot(kind="bar")
    plt.title("Orders by Time Period")
    plt.xlabel("Time Period")
    plt.ylabel("Number of Orders")
    plt.tight_layout()
    plt.savefig(CHART_DIR / "period_orders.png", dpi=130)
    plt.close()
    chart_paths["period"] = "charts/period_orders.png"

    # Popular dishes by quantity
    dishes = df.groupby("dish_name")["quantity"].sum().sort_values(ascending=False).head(10)
    plt.figure(figsize=(9, 4))
    dishes.sort_values().plot(kind="barh")
    plt.title("Top 10 Popular Dishes by Quantity")
    plt.xlabel("Total Quantity Ordered")
    plt.ylabel("Dish")
    plt.tight_layout()
    plt.savefig(CHART_DIR / "popular_dishes.png", dpi=130)
    plt.close()
    chart_paths["dishes"] = "charts/popular_dishes.png"
    return chart_paths

@app.route("/")
def dashboard():
    df = load_orders()
    charts = make_charts(df)
    total_orders = len(df)
    total_quantity = int(df["quantity"].sum()) if not df.empty else 0
    if not df.empty:
        hourly = df.groupby("hour").size()
        peak_hour = int(hourly.idxmax())
        peak_hour_label = f"{peak_hour:02d}:00 - {peak_hour:02d}:59"
        peak_period = df["time_period"].value_counts().idxmax()
        popular_dish = df.groupby("dish_name")["quantity"].sum().idxmax()
    else:
        peak_hour_label, peak_period, popular_dish = "No data", "No data", "No data"
    return render_template(
        "index.html", total_orders=total_orders, total_quantity=total_quantity,
        peak_hour=peak_hour_label, peak_period=peak_period,
        popular_dish=popular_dish, charts=charts
    )

@app.route("/orders")
def orders():
    df = load_orders()
    records = df.drop(columns=["order_datetime", "hour", "time_period"], errors="ignore").to_dict("records")
    return render_template("orders.html", orders=records)

@app.route("/add", methods=["GET", "POST"])
def add_order():
    if request.method == "POST":
        order_date = request.form.get("order_date", "").strip()
        order_time = request.form.get("order_time", "").strip()
        dish_name = request.form.get("dish_name", "").strip()
        quantity = request.form.get("quantity", "").strip()
        try:
            datetime.strptime(order_date, "%Y-%m-%d")
            datetime.strptime(order_time, "%H:%M")
            quantity_value = int(quantity)
            if not dish_name or quantity_value <= 0:
                raise ValueError
        except ValueError:
            flash("Enter a valid date, time, dish name, and quantity greater than zero.", "error")
            return redirect(url_for("add_order"))
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO orders(order_date, order_time, dish_name, quantity) VALUES (?, ?, ?, ?)",
                (order_date, order_time, dish_name, quantity_value)
            )
        flash("Order added successfully.", "success")
        return redirect(url_for("orders"))
    return render_template("add_order.html")

@app.route("/upload", methods=["GET", "POST"])
def upload_csv():
    if request.method == "POST":
        uploaded = request.files.get("file")
        if not uploaded or not uploaded.filename.lower().endswith(".csv"):
            flash("Please choose a CSV file.", "error")
            return redirect(url_for("upload_csv"))
        try:
            df = pd.read_csv(uploaded)
            df.columns = [str(c).strip().lower() for c in df.columns]
            missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
            if missing:
                flash("CSV is missing required columns: " + ", ".join(missing), "error")
                return redirect(url_for("upload_csv"))
            df = df[REQUIRED_COLUMNS].copy()
            df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce").dt.strftime("%Y-%m-%d")
            df["order_time"] = pd.to_datetime(df["order_time"], errors="coerce").dt.strftime("%H:%M")
            df["dish_name"] = df["dish_name"].astype(str).str.strip()
            df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
            df = df.dropna(subset=REQUIRED_COLUMNS)
            df = df[(df["dish_name"] != "") & (df["quantity"] > 0)]
            df["quantity"] = df["quantity"].astype(int)
            df = df.drop_duplicates(subset=REQUIRED_COLUMNS)
            if df.empty:
                flash("No valid records were found in the CSV file.", "error")
                return redirect(url_for("upload_csv"))
            with get_connection() as conn:
                conn.executemany(
                    "INSERT INTO orders(order_date, order_time, dish_name, quantity) VALUES (?, ?, ?, ?)",
                    list(df.itertuples(index=False, name=None))
                )
            flash(f"Imported {len(df)} valid order records. Invalid and duplicate rows were skipped.", "success")
            return redirect(url_for("orders"))
        except Exception as exc:
            flash(f"Could not process the CSV file: {exc}", "error")
            return redirect(url_for("upload_csv"))
    return render_template("upload.html")

@app.route("/analysis")
def analysis():
    df = load_orders()
    period_order = ["Morning", "Afternoon", "Evening", "Night"]
    if df.empty:
        period_rows, dish_rows, hourly_rows = [], [], []
        peak_text = "No order data available."
    else:
        period_rows = [
            {"period": p, "orders": int((df["time_period"] == p).sum()),
             "quantity": int(df.loc[df["time_period"] == p, "quantity"].sum())}
            for p in period_order
        ]
        dish_summary = df.groupby("dish_name").agg(
            order_count=("dish_name", "size"), total_quantity=("quantity", "sum")
        ).sort_values("total_quantity", ascending=False).head(10).reset_index()
        dish_rows = dish_summary.to_dict("records")
        hourly = df.groupby("hour").size().sort_values(ascending=False)
        hourly_rows = [{"hour": int(h), "orders": int(n)} for h, n in hourly.items()]
        top = hourly.index[0]
        peak_text = f"Highest order activity is recorded at {top:02d}:00–{top:02d}:59 with {int(hourly.iloc[0])} orders in the current dataset."
    return render_template("analysis.html", period_rows=period_rows, dish_rows=dish_rows,
                           hourly_rows=hourly_rows, peak_text=peak_text)

@app.route("/download-report")
def download_report():
    df = load_orders()
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.drop(columns=["order_datetime"], errors="ignore").to_excel(writer, index=False, sheet_name="Cleaned Orders")
        if not df.empty:
            df.groupby("time_period").agg(
                order_count=("id", "count"), total_quantity=("quantity", "sum")
            ).reset_index().to_excel(writer, index=False, sheet_name="Period Analysis")
            df.groupby("dish_name").agg(
                order_count=("id", "count"), total_quantity=("quantity", "sum")
            ).sort_values("total_quantity", ascending=False).reset_index().to_excel(
                writer, index=False, sheet_name="Popular Dishes"
            )
    output.seek(0)
    return send_file(output, as_attachment=True, download_name="food_delivery_analysis.xlsx",
                     mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

@app.route("/reset-sample")
def reset_sample():
    with get_connection() as conn:
        conn.execute("DELETE FROM orders")
    seed_sample_data()
    flash("Sample data restored.", "success")
    return redirect(url_for("dashboard"))

if __name__ == "__main__":
    init_db()
    seed_sample_data()
    app.run(debug=True)
