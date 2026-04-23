from flask import Flask, render_template, request, redirect
def role_required(role):
    def wrapper(func):
        def decorated(*args, **kwargs):
            if current_user.role != role:
                return redirect("/dashboard")
            return func(*args, **kwargs)
        decorated.__name__ = func.__name__
        return decorated
    return wrapper
from models import db, User, Complaint, Product, Order
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import pymysql, os

pymysql.install_as_MySQLdb()

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql+pymysql://root:@localhost/community_db'
app.config['SECRET_KEY'] = 'secret123'

db.init_app(app)

login_manager = LoginManager(app)

UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

with app.app_context():
    db.create_all()

# LOGIN
@app.route("/", methods=["GET","POST"])
def login():
    if request.method == "POST":
        user = User.query.filter_by(username=request.form["username"]).first()
        if user and check_password_hash(user.password, request.form["password"]):
            login_user(user)
            return redirect("/dashboard")
    return render_template("login.html")

# REGISTER
@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        user = User(
            username=request.form["username"],
            password=generate_password_hash(request.form["password"]),
            role=request.form["role"]
        )
        db.session.add(user)
        db.session.commit()
        return redirect("/")
    return render_template("register.html")

# DASHBOARD
@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.role == "citizen":
        return redirect("/citizen")
    elif current_user.role == "mro":
        return redirect("/mro")
    elif current_user.role == "vendor":
        return redirect("/vendor")
    else:
        return redirect("/marketplace")

# CITIZEN
@app.route("/citizen", methods=["GET","POST"])
@login_required
@role_required("citizen")
def citizen():
    if request.method == "POST":
        photo = request.files["photo"]
        filename = photo.filename
        photo.save(os.path.join(UPLOAD_FOLDER, filename))

        complaint = Complaint(
            issue=request.form["issue"],
            location=request.form["location"],
            photo=filename,
            status="Pending"
        )
        db.session.add(complaint)
        db.session.commit()

    return render_template("citizen.html")

# MRO
@app.route("/mro")
@login_required
@role_required("mro")
def mro():
    return render_template("mro.html",
        complaints=Complaint.query.all(),
        products=Product.query.all(),
        orders=Order.query.all()
    )

@app.route("/approve/<int:id>")
def approve(id):
    Complaint.query.get(id).status = "Approved"
    db.session.commit()
    return redirect("/mro")

@app.route("/complete/<int:id>")
def complete(id):
    Complaint.query.get(id).status = "Completed"
    db.session.commit()
    return redirect("/mro")

# VENDOR
@app.route("/vendor", methods=["GET","POST"])
@login_required
@role_required("vendor")
def vendor():
    if request.method == "POST":
        db.session.add(Product(
            name=request.form["name"],
            price=int(request.form["price"]),
            stock=int(request.form["stock"])
        ))
        db.session.commit()

    return render_template("vendor.html", products=Product.query.all())

# MARKETPLACE
@app.route("/marketplace", methods=["GET","POST"])
@login_required
def marketplace():
    success_product_id = None
    message = ""

    if request.method == "POST":
        product_id = int(request.form["product_id"])
        quantity = int(request.form["quantity"])

        product = Product.query.get(product_id)

        if quantity <= product.stock:
            product.stock -= quantity
            total = quantity * product.price

            order = Order(
                product_name=product.name,
                quantity=quantity,
                total_price=total
            )

            db.session.add(order)
            db.session.commit()

            success_product_id = product_id
            message = "Purchase Successful ✅"
        else:
            message = "Stock not available ❌"

    return render_template("marketplace.html",
        products=Product.query.all(),
        orders=Order.query.all(),
        message=message,
        success_product_id=success_product_id
    )

# ADMIN
@app.route("/admin")
@login_required
@role_required("admin")
def admin():
    return render_template("admin.html",
        users=User.query.all(),
        orders=Order.query.all()
    )
# CONTRACTOR 
@app.route("/contractor", methods=["GET","POST"])
@login_required
@role_required("contractor")
def contractor():
    message = ""

    if request.method == "POST":
        product = Product.query.get(int(request.form["product_id"]))
        qty = int(request.form["quantity"])

        if qty <= product.stock:
            product.stock -= qty
            total = qty * product.price

            order = Order(
                product_name=product.name,
                quantity=qty,
                total_price=total
            )

            db.session.add(order)
            db.session.commit()

            message = "Purchase Successful ✅"
        else:
            message = "Stock not available ❌"

    return render_template("contractor.html",
        products=Product.query.all(),
        orders=Order.query.all(),
        message=message
    )
    
# PUBLIC ISSUES
@app.route("/public")
@login_required
def public():
    return render_template("public.html",
        complaints=Complaint.query.all()
    )
    
@app.route("/logout")
def logout():
    logout_user()
    return redirect("/")

if __name__ == "__main__":
    app.run(debug=True)