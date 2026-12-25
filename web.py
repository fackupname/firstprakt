import sqlite3
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = 'dotamarket_secret_key'
DB_PATH = 'dotamarket.db'


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


@app.route('/')
def index():
    conn = get_db()
    search = request.args.get('search', '').strip()
    rarity = request.args.get('rarity', '').strip()
    sort = request.args.get('sort', 'id')

    query = """
        SELECT i.id, i.name, i.price, i.stock,
               h.name AS hero_name,
               r.name AS rarity_name,
               s.name AS slot_name
        FROM items i
        LEFT JOIN heroes h ON i.hero_id = h.id
        LEFT JOIN rarities r ON i.rarity_id = r.id
        LEFT JOIN slots s ON i.slot_id = s.id
        WHERE 1=1
    """
    params = []

    if search:
        query += " AND i.name LIKE ?"
        params.append(f"%{search}%")
    if rarity:
        query += " AND r.name = ?"
        params.append(rarity)

    sort_map = {
        'price_asc': 'i.price ASC',
        'price_desc': 'i.price DESC',
        'name': 'i.name ASC',
        'id': 'i.id ASC'
    }
    query += f" ORDER BY {sort_map.get(sort, 'i.id ASC')}"

    items = conn.execute(query, params).fetchall()
    rarities = conn.execute("SELECT name FROM rarities").fetchall()

    cart = session.get('cart', {})
    cart_items = []
    total_price = 0
    for item_id, qty in cart.items():
        row = conn.execute("SELECT id, name, price, stock FROM items WHERE id = ?", (item_id,)).fetchone()
        if row:
            subtotal = row['price'] * qty
            total_price += subtotal
            cart_items.append({
                'id': row['id'],
                'name': row['name'],
                'price': row['price'],
                'qty': qty,
                'subtotal': subtotal
            })

    orders = []
    user = session.get('user')
    if user:
        if user['role'] in ('admin', 'manager'):
            orders = conn.execute("""
                SELECT o.id, o.order_date, u.full_name, o.total_price, o.status
                FROM orders o
                JOIN users u ON o.user_id = u.id
                ORDER BY o.id DESC
            """).fetchall()
        else:
            orders = conn.execute("""
                SELECT o.id, o.order_date, u.full_name, o.total_price, o.status
                FROM orders o
                JOIN users u ON o.user_id = u.id
                WHERE o.user_id = ?
                ORDER BY o.id DESC
            """, (user['id'],)).fetchall()

    conn.close()
    return render_template(
        'index.html',
        items=items,
        rarities=rarities,
        cart_items=cart_items,
        total_price=total_price,
        orders=orders,
        search=search,
        rarity=rarity,
        sort=sort
    )


@app.route('/login', methods=['POST'])
def login():
    email = request.form.get('email', '').strip()
    password = request.form.get('password', '').strip()

    conn = get_db()
    user = conn.execute("""
        SELECT u.id, u.full_name, u.email, r.name AS role
        FROM users u
        JOIN roles r ON u.role_id = r.id
        WHERE u.email = ? AND u.password = ?
    """, (email, password)).fetchone()
    conn.close()

    if user:
        session['user'] = dict(user)
        flash(f"Добро пожаловать, {user['full_name']} ({user['role']})!", "success")
    else:
        flash("Неверный email или пароль.", "error")
    return redirect(url_for('index'))


@app.route('/logout')
def logout():
    session.clear()
    flash("Вы вышли из аккаунта.", "info")
    return redirect(url_for('index'))


@app.route('/cart/add/<int:item_id>', methods=['POST'])
def add_to_cart(item_id):
    conn = get_db()
    item = conn.execute("SELECT id, name, stock FROM items WHERE id = ?", (item_id,)).fetchone()
    conn.close()

    if not item or item['stock'] <= 0:
        flash("Товар отсутствует на складе.", "error")
        return redirect(url_for('index'))

    cart = session.get('cart', {})
    str_id = str(item_id)
    current_qty = cart.get(str_id, 0)

    if current_qty + 1 > item['stock']:
        flash(f"Недостаточно товара на складе (доступно: {item['stock']} шт.).", "error")
    else:
        cart[str_id] = current_qty + 1
        session['cart'] = cart
        flash(f"Предмет «{item['name']}» добавлен в корзину.", "success")

    return redirect(url_for('index'))


@app.route('/cart/clear', methods=['POST'])
def clear_cart():
    session['cart'] = {}
    return redirect(url_for('index'))


@app.route('/checkout', methods=['POST'])
def checkout():
    user = session.get('user')
    if not user:
        flash("Для оформления заказа необходимо войти в систему.", "error")
        return redirect(url_for('index'))

    cart = session.get('cart', {})
    if not cart:
        flash("Корзина пуста.", "error")
        return redirect(url_for('index'))

    payment_method = request.form.get('payment_method', 'СБП')
    conn = get_db()
    try:
        total_price = 0
        order_positions = []

        for str_id, qty in cart.items():
            item = conn.execute("SELECT id, name, price, stock FROM items WHERE id = ?", (int(str_id),)).fetchone()
            if not item or item['stock'] < qty:
                raise ValueError(f"Недостаточно остатков для товара ID {str_id}")
            total_price += item['price'] * qty
            order_positions.append((item['id'], qty, item['price']))

        cur = conn.cursor()
        cur.execute("""
            INSERT INTO orders (user_id, order_date, payment_method, total_price, status)
            VALUES (?, DATE('now'), ?, ?, 'Ожидает')
        """, (user['id'], payment_method, total_price))
        order_id = cur.lastrowid

        for item_id, qty, price in order_positions:
            cur.execute("""
                INSERT INTO order_items (order_id, item_id, quantity, price_at_purchase)
                VALUES (?, ?, ?, ?)
            """, (order_id, item_id, qty, price))
            cur.execute("UPDATE items SET stock = stock - ? WHERE id = ?", (qty, item_id))

        conn.commit()
        session['cart'] = {}
        flash(f"Заказ #{order_id} успешно оформлен на сумму {total_price:.2f} ₽!", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Ошибка при оформлении заказа: {e}", "error")
    finally:
        conn.close()

    return redirect(url_for('index'))


@app.route('/admin/item/update', methods=['POST'])
def admin_update_item():
    user = session.get('user')
    if not user or user['role'] not in ('admin', 'manager'):
        flash("Недостаточно прав доступа.", "error")
        return redirect(url_for('index'))

    try:
        item_id = int(request.form.get('item_id'))
        price = float(request.form.get('price'))
        stock = int(request.form.get('stock'))
        if price < 0 or stock < 0:
            raise ValueError("Цена и остаток не могут быть отрицательными.")

        conn = get_db()
        conn.execute("UPDATE items SET price = ?, stock = ? WHERE id = ?", (price, stock, item_id))
        conn.commit()
        conn.close()
        flash(f"Данные товара #{item_id} обновлены.", "success")
    except Exception as e:
        flash(f"Ошибка обновления: {e}", "error")

    return redirect(url_for('index'))


@app.route('/admin/order/status', methods=['POST'])
def admin_update_order():
    user = session.get('user')
    if not user or user['role'] not in ('admin', 'manager'):
        flash("Недостаточно прав доступа.", "error")
        return redirect(url_for('index'))

    order_id = request.form.get('order_id')
    status = request.form.get('status')
    conn = get_db()
    conn.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    conn.commit()
    conn.close()
    flash(f"Статус заказа #{order_id} изменён на «{status}».", "success")
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True)
