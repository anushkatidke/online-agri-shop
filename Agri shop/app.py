from flask import Flask, render_template, request, redirect, session
from database import get_connection

app = Flask(__name__)

app.secret_key = "onlineagri_secret_key"


# ================= HOME =================

@app.route("/")
def home():
    return render_template("index.html")


# ================= PRODUCTS =================

@app.route("/products")
def products():
    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, name, price, image, category
            FROM products
            ORDER BY id
        """)

        products = cursor.fetchall()

        cursor.close()
        connection.close()

        return render_template("products.html", products=products)

    except Exception as e:
        return f"Products Error: {e}"


# ================= ADD TO CART =================

@app.route("/add_to_cart/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):

    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO cart (user_id, product_id, quantity)
            VALUES (%s, %s, 1)
            ON CONFLICT (user_id, product_id)
            DO UPDATE
            SET quantity = cart.quantity + 1
        """, (user_id, product_id))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect("/cart")

    except Exception as e:
        return f"Add To Cart Error: {e}"


# ================= CART =================

@app.route("/cart")
def cart():

    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                cart.id,
                products.name,
                products.price,
                products.image,
                cart.quantity,
                products.price * cart.quantity AS total
            FROM cart
            JOIN products
            ON cart.product_id = products.id
            WHERE cart.user_id = %s
            ORDER BY cart.id
        """, (user_id,))

        cart_items = cursor.fetchall()

        cursor.close()
        connection.close()

        grand_total = sum(
            float(item[5]) for item in cart_items
        )

        return render_template(
            "cart.html",
            cart_items=cart_items,
            grand_total=grand_total
        )

    except Exception as e:
        return f"Cart Error: {e}"


# ================= INCREASE QUANTITY =================

@app.route("/increase/<int:cart_id>", methods=["POST"])
def increase(cart_id):

    if "user_id" not in session:
        return redirect("/login")

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE cart
            SET quantity = quantity + 1
            WHERE id = %s
            AND user_id = %s
        """, (cart_id, session["user_id"]))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect("/cart")

    except Exception as e:
        return f"Increase Error: {e}"


# ================= DECREASE QUANTITY =================

@app.route("/decrease/<int:cart_id>", methods=["POST"])
def decrease(cart_id):

    if "user_id" not in session:
        return redirect("/login")

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE cart
            SET quantity = quantity - 1
            WHERE id = %s
            AND user_id = %s
            AND quantity > 1
        """, (cart_id, session["user_id"]))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect("/cart")

    except Exception as e:
        return f"Decrease Error: {e}"


# ================= REMOVE FROM CART =================

@app.route("/remove_from_cart/<int:cart_id>", methods=["POST"])
def remove_from_cart(cart_id):

    if "user_id" not in session:
        return redirect("/login")

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            DELETE FROM cart
            WHERE id = %s
            AND user_id = %s
        """, (cart_id, session["user_id"]))

        connection.commit()

        cursor.close()
        connection.close()

        return redirect("/cart")

    except Exception as e:
        return f"Remove Cart Error: {e}"


# ================= ABOUT =================

@app.route("/about")
def about():
    return render_template("about.html")


# ================= CONTACT =================

@app.route("/contact")
def contact():
    return render_template("contact.html")


# ================= REGISTER =================

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        mobile = request.form["mobile"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            return "Passwords do not match!"

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute("""
                INSERT INTO users
                (name, email, mobile, password)
                VALUES (%s, %s, %s, %s)
            """, (name, email, mobile, password))

            connection.commit()

            cursor.close()
            connection.close()

            return redirect("/login")

        except Exception as e:
            return f"Registration Error: {e}"

    return render_template("register.html")


# ================= LOGIN =================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute("""
                SELECT id, name
                FROM users
                WHERE email = %s
                AND password = %s
            """, (email, password))

            user = cursor.fetchone()

            cursor.close()
            connection.close()

            if user:

                session["user_id"] = user[0]
                session["user_name"] = user[1]

                return redirect("/")

            else:
                return "Invalid email or password!"

        except Exception as e:
            return f"Login Error: {e}"

    return render_template("login.html")


# ================= LOGOUT =================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/")


# ================= CHECKOUT =================

@app.route("/checkout", methods=["GET", "POST"])
def checkout():

    if "user_id" not in session:
        return redirect("/login")

    user_id = session["user_id"]

    if request.method == "POST":

        name = request.form["name"]
        mobile = request.form["mobile"]
        address = request.form["address"]

        try:
            connection = get_connection()
            cursor = connection.cursor()

            cursor.execute("""
                SELECT products.price, cart.quantity
                FROM cart
                JOIN products
                ON cart.product_id = products.id
                WHERE cart.user_id = %s
            """, (user_id,))

            items = cursor.fetchall()

            if not items:
                cursor.close()
                connection.close()
                return "Your cart is empty!"

            total = sum(
                float(price) * quantity
                for price, quantity in items
            )

            cursor.execute("""
                INSERT INTO orders
                (user_id, total_amount, name, mobile, address)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
            """, (
                user_id,
                total,
                name,
                mobile,
                address
            ))

            order_id = cursor.fetchone()[0]

            cursor.execute("""
                DELETE FROM cart
                WHERE user_id = %s
            """, (user_id,))

            connection.commit()

            cursor.close()
            connection.close()

            return render_template(
                "order_success.html",
                order_id=order_id,
                total=total
            )

        except Exception as e:
            return f"Checkout Error: {e}"

    return render_template("checkout.html")


# ================= RUN APPLICATION =================

if __name__ == "__main__":
    app.run(debug=True)