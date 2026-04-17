from __future__ import annotations

import os
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from flask import (
    Flask,
    flash,
    g,
    make_response,
    redirect,
    render_template,
    request,
    send_from_directory,
    url_for,
)
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

if os.getenv("DATA_DIR"):
    DATA_DIR = Path(os.getenv("DATA_DIR", "")).resolve()
    DATABASE_PATH = Path(os.getenv("DATABASE_PATH", DATA_DIR / "family_orders.db")).resolve()
    UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", DATA_DIR / "uploads")).resolve()
else:
    DATA_DIR = BASE_DIR
    DATABASE_PATH = Path(os.getenv("DATABASE_PATH", BASE_DIR / "family_orders.db")).resolve()
    UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", STATIC_DIR / "uploads")).resolve()

ALLOWED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".webp"}
UPLOADS_IN_STATIC = UPLOAD_DIR.is_relative_to(STATIC_DIR.resolve())

DEFAULT_USERS = ["阿公", "阿嬤", "爸爸", "媽媽", "大姑姑", "弟弟", "姐姐"]
USER_STYLES = {
    "阿公": {"emoji": "👴", "color": "#8B6551", "bg_color": "#FFF0E6"},
    "阿嬤": {"emoji": "👵", "color": "#C2707A", "bg_color": "#FFF0F3"},
    "爸爸": {"emoji": "👨", "color": "#7B8B6F", "bg_color": "#F0F5EC"},
    "媽媽": {"emoji": "👩", "color": "#C28B6F", "bg_color": "#FFF5EE"},
    "大姑姑": {"emoji": "👩‍🦱", "color": "#9B7EC8", "bg_color": "#F5F0FF"},
    "弟弟": {"emoji": "🧑", "color": "#5B8BB5", "bg_color": "#EEF4FF"},
    "姐姐": {"emoji": "🌷", "color": "#C27090", "bg_color": "#FFF0F5"},
}
EXAMPLE_MEALS = ["雞腿便當", "排骨便當", "魚排便當", "素食便當", "控肉便當"]

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "family-order-dev-key")
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024


def ensure_project_files() -> None:
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        connection = sqlite3.connect(DATABASE_PATH)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.db = connection
    return g.db


@app.teardown_appcontext
def close_db(_: BaseException | None) -> None:
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def init_db() -> None:
    ensure_project_files()
    connection = sqlite3.connect(DATABASE_PATH)
    cursor = connection.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS menu (
            id INTEGER PRIMARY KEY,
            store_name TEXT,
            image_path TEXT,
            is_open INTEGER,
            deadline TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL,
            menu_id INTEGER NOT NULL,
            item_text TEXT,
            quantity INTEGER,
            note TEXT,
            FOREIGN KEY (user_id) REFERENCES users (id),
            FOREIGN KEY (menu_id) REFERENCES menu (id)
        )
        """
    )

    existing_count = cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if existing_count == 0:
        cursor.executemany("INSERT INTO users (name) VALUES (?)", [(name,) for name in DEFAULT_USERS])

    connection.commit()
    connection.close()


def normalize_deadline(raw_value: str) -> str:
    value = raw_value.strip()
    if not value:
        return ""
    try:
        return datetime.fromisoformat(value).isoformat(timespec="minutes")
    except ValueError:
        return value


def parse_deadline(raw_value: str | None) -> datetime | None:
    if not raw_value:
        return None
    try:
        return datetime.fromisoformat(raw_value)
    except ValueError:
        return None


def format_deadline(raw_value: str | None) -> str:
    parsed = parse_deadline(raw_value)
    if not parsed:
        return "尚未設定"
    return parsed.strftime("%Y/%m/%d %H:%M")


def deadline_to_input(raw_value: str | None) -> str:
    parsed = parse_deadline(raw_value)
    if not parsed:
        return ""
    return parsed.isoformat(timespec="minutes")


def deadline_passed(raw_value: str | None) -> bool:
    parsed = parse_deadline(raw_value)
    if not parsed:
        return False
    return datetime.now() > parsed


def decorate_user(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
    user = dict(row)
    user.update(USER_STYLES.get(user["name"], {"emoji": "🙂", "color": "#6B7280", "bg_color": "#F7F4EF"}))
    return user


def menu_image_url(menu_row: sqlite3.Row | dict[str, Any] | None) -> str | None:
    if not menu_row:
        return None
    image_path = dict(menu_row).get("image_path")
    if not image_path:
        return None
    filename = Path(image_path).name
    if UPLOADS_IN_STATIC:
        relative_upload_dir = UPLOAD_DIR.relative_to(STATIC_DIR).as_posix().strip("/")
        return url_for("static", filename=f"{relative_upload_dir}/{filename}")
    return url_for("uploaded_file", filename=filename)


def fetch_users() -> list[dict[str, Any]]:
    rows = get_db().execute("SELECT id, name FROM users ORDER BY id").fetchall()
    return [decorate_user(row) for row in rows]


def fetch_user(user_id: int) -> dict[str, Any] | None:
    row = get_db().execute("SELECT id, name FROM users WHERE id = ?", (user_id,)).fetchone()
    return decorate_user(row) if row else None


def fetch_latest_menu() -> sqlite3.Row | None:
    return get_db().execute(
        "SELECT * FROM menu ORDER BY datetime(created_at) DESC, id DESC LIMIT 1"
    ).fetchone()


def fetch_menu(menu_id: int | None) -> sqlite3.Row | None:
    if not menu_id:
        return None
    return get_db().execute("SELECT * FROM menu WHERE id = ?", (menu_id,)).fetchone()


def fetch_menu_history() -> list[sqlite3.Row]:
    return get_db().execute("SELECT * FROM menu ORDER BY datetime(created_at) DESC, id DESC").fetchall()


def fetch_order(user_id: int, menu_id: int) -> sqlite3.Row | None:
    return get_db().execute(
        """
        SELECT *
        FROM orders
        WHERE user_id = ? AND menu_id = ?
        ORDER BY id ASC
        LIMIT 1
        """,
        (user_id, menu_id),
    ).fetchone()


def fetch_orders(menu_id: int) -> list[dict[str, Any]]:
    rows = get_db().execute(
        """
        SELECT orders.id, orders.user_id, orders.menu_id, orders.item_text, orders.quantity, orders.note,
               users.name AS user_name
        FROM orders
        JOIN users ON users.id = orders.user_id
        WHERE orders.menu_id = ?
        ORDER BY users.id ASC
        """,
        (menu_id,),
    ).fetchall()

    items: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        item.update(USER_STYLES.get(item["user_name"], {}))
        items.append(item)
    return items


def fetch_unordered_users(menu_id: int, users: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ordered_ids = {row["user_id"] for row in fetch_orders(menu_id)}
    return [user for user in users if user["id"] not in ordered_ids]


def save_uploaded_image(file_storage) -> str | None:
    if not file_storage or not file_storage.filename:
        return None

    original_name = secure_filename(file_storage.filename)
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED_IMAGE_EXTENSIONS:
        raise ValueError("請上傳 JPG、PNG、GIF 或 WebP 格式的圖片。")

    stem = Path(original_name).stem[:40] or "menu"
    filename = f"{datetime.now().strftime('%Y%m%d%H%M%S')}-{stem}{suffix}"
    save_path = UPLOAD_DIR / filename
    file_storage.save(save_path)
    return filename


@app.context_processor
def inject_template_helpers() -> dict[str, Any]:
    return {
        "format_deadline": format_deadline,
        "deadline_to_input": deadline_to_input,
        "menu_image_url": menu_image_url,
        "deadline_passed": deadline_passed,
        "example_meals": EXAMPLE_MEALS,
    }


@app.get("/")
def index():
    users = fetch_users()
    current_menu = fetch_latest_menu()
    orders = fetch_orders(current_menu["id"]) if current_menu else []
    ordered_user_ids = {order["user_id"] for order in orders}

    return render_template(
        "index.html",
        menu=current_menu,
        users=users,
        ordered_user_ids=ordered_user_ids,
        ordered_count=len(ordered_user_ids),
    )


@app.get("/order/<int:user_id>")
def order_page(user_id: int):
    user = fetch_user(user_id)
    if not user:
        flash("找不到這位家庭成員。", "error")
        return redirect(url_for("index"))

    current_menu = fetch_latest_menu()
    existing_order = fetch_order(user_id, current_menu["id"]) if current_menu else None
    saved = request.args.get("saved") == "1"

    return render_template(
        "order.html",
        user=user,
        menu=current_menu,
        existing_order=existing_order,
        saved=saved,
    )


@app.post("/submit_order")
def submit_order():
    user_id = request.form.get("user_id", type=int)
    user = fetch_user(user_id or 0)
    current_menu = fetch_latest_menu()

    if not user or not current_menu:
        flash("目前沒有可使用的菜單，請先回首頁確認。", "error")
        return redirect(url_for("index"))

    if not current_menu["is_open"]:
        flash("今天目前沒有開放訂餐。", "error")
        return redirect(url_for("order_page", user_id=user_id))

    item_text = request.form.get("item_text", "").strip()
    note = request.form.get("note", "").strip()
    quantity = request.form.get("quantity", type=int) or 1
    quantity = max(1, quantity)

    if not item_text:
        flash("請填寫想吃的餐點。", "error")
        return redirect(url_for("order_page", user_id=user_id))

    db = get_db()
    existing_order = fetch_order(user_id, current_menu["id"])
    if existing_order:
        db.execute(
            """
            UPDATE orders
            SET item_text = ?, quantity = ?, note = ?
            WHERE id = ?
            """,
            (item_text, quantity, note, existing_order["id"]),
        )
    else:
        db.execute(
            """
            INSERT INTO orders (user_id, menu_id, item_text, quantity, note)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, current_menu["id"], item_text, quantity, note),
        )
    db.commit()

    flash("已成功送出訂單，你之後還可以回來修改。", "success")
    return redirect(url_for("order_page", user_id=user_id, saved=1))


@app.get("/admin")
def admin():
    users = fetch_users()
    menu_history = fetch_menu_history()
    latest_menu = fetch_latest_menu()
    selected_menu_id = request.args.get("menu_id", type=int)

    if selected_menu_id:
        selected_menu = fetch_menu(selected_menu_id)
        if not selected_menu:
            selected_menu = latest_menu
    else:
        selected_menu = latest_menu

    orders = fetch_orders(selected_menu["id"]) if selected_menu else []
    unordered_users = fetch_unordered_users(selected_menu["id"], users) if selected_menu else users
    is_history_view = bool(selected_menu and latest_menu and selected_menu["id"] != latest_menu["id"])

    return render_template(
        "admin.html",
        menu_history=menu_history,
        latest_menu=latest_menu,
        selected_menu=selected_menu,
        is_history_view=is_history_view,
        orders=orders,
        unordered_users=unordered_users,
        users=users,
        total_quantity=sum(order["quantity"] for order in orders),
    )


@app.post("/admin/save_menu")
def save_menu():
    action = request.form.get("action", "update")
    latest_menu = fetch_latest_menu()
    db = get_db()

    if action == "create_today":
        store_name = latest_menu["store_name"] if latest_menu else ""
        deadline = latest_menu["deadline"] if latest_menu else ""
        cursor = db.execute(
            """
            INSERT INTO menu (store_name, image_path, is_open, deadline)
            VALUES (?, ?, ?, ?)
            """,
            (store_name, None, 1, deadline),
        )
        db.commit()
        flash("已建立新的今日菜單，現在可以開始編輯。", "success")
        return redirect(url_for("admin", menu_id=cursor.lastrowid))

    selected_menu_id = request.form.get("menu_id", type=int)
    if latest_menu and selected_menu_id and selected_menu_id != latest_menu["id"]:
        flash("歷史菜單僅供查看，請切回最新菜單再編輯。", "error")
        return redirect(url_for("admin", menu_id=selected_menu_id))

    store_name = request.form.get("store_name", "").strip()
    deadline = normalize_deadline(request.form.get("deadline", ""))
    is_open = 1 if request.form.get("is_open") == "on" else 0
    image_path = latest_menu["image_path"] if latest_menu else None

    try:
        new_image_path = save_uploaded_image(request.files.get("menu_image"))
        if new_image_path:
            image_path = new_image_path
    except ValueError as error:
        flash(str(error), "error")
        menu_id = latest_menu["id"] if latest_menu else None
        return redirect(url_for("admin", menu_id=menu_id))

    if latest_menu:
        db.execute(
            """
            UPDATE menu
            SET store_name = ?, image_path = ?, is_open = ?, deadline = ?
            WHERE id = ?
            """,
            (store_name, image_path, is_open, deadline, latest_menu["id"]),
        )
        menu_id = latest_menu["id"]
        flash("今日菜單已更新。", "success")
    else:
        cursor = db.execute(
            """
            INSERT INTO menu (store_name, image_path, is_open, deadline)
            VALUES (?, ?, ?, ?)
            """,
            (store_name, image_path, is_open, deadline),
        )
        menu_id = cursor.lastrowid
        flash("第一份菜單已建立。", "success")

    db.commit()
    return redirect(url_for("admin", menu_id=menu_id))


@app.get("/uploads/<path:filename>")
def uploaded_file(filename: str):
    return send_from_directory(str(UPLOAD_DIR), filename)


@app.get("/sw.js")
def service_worker():
    response = make_response(send_from_directory(str(STATIC_DIR / "js"), "sw.js"))
    response.headers["Content-Type"] = "application/javascript"
    response.headers["Cache-Control"] = "no-cache"
    response.headers["Service-Worker-Allowed"] = "/"
    return response


init_db()


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
