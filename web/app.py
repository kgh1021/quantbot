"""
QuantBot Web Application

Flask-based web interface with authentication and Stripe payments.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask, render_template, request, jsonify, redirect, url_for, flash
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from flask_bcrypt import Bcrypt
import stripe

from quant_job_bot import QuantJobBot
from config.settings import (
    SECRET_KEY, HOST, PORT, DEBUG,
    STRIPE_SECRET_KEY, STRIPE_PUBLISHABLE_KEY, STRIPE_WEBHOOK_SECRET,
    STRIPE_PRICE_PRO, STRIPE_PRICE_TEAM, SUBSCRIPTION_TIERS
)
from config.job_boards import JOB_BOARDS, TOP_FIRMS
from database import (
    init_db, save_job, create_alert, get_user_alerts, delete_alert,
    create_user, get_user_by_email, get_user_by_id,
    update_user_subscription, check_and_update_search_limit,
    get_user_search_count, log_search
)

app = Flask(__name__)
app.secret_key = SECRET_KEY

# Initialize extensions
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

# Initialize Stripe
stripe.api_key = STRIPE_SECRET_KEY

# Initialize bot and database
bot = QuantJobBot()
init_db()


# ============== User Model ==============

class User(UserMixin):
    def __init__(self, user_data):
        self.id = user_data['id']
        self.email = user_data['email']
        self.name = user_data.get('name', '')
        self.subscription_tier = user_data.get('subscription_tier', 'free')
        self.stripe_customer_id = user_data.get('stripe_customer_id')

    @staticmethod
    def get(user_id):
        user_data = get_user_by_id(user_id)
        if user_data:
            return User(user_data)
        return None


@login_manager.user_loader
def load_user(user_id):
    return User.get(int(user_id))


# ============== Public Routes ==============

@app.route("/")
def index():
    """Home page - landing for logged out, dashboard for logged in."""
    if current_user.is_authenticated:
        searches_used = get_user_search_count(current_user.id)
        tier_info = SUBSCRIPTION_TIERS.get(current_user.subscription_tier, SUBSCRIPTION_TIERS['free'])
        return render_template(
            "dashboard.html",
            roles=bot.ROLE_OPTIONS,
            experience_levels=bot.EXPERIENCE_LEVELS,
            job_boards=JOB_BOARDS,
            top_firms=TOP_FIRMS,
            searches_used=searches_used,
            tier_info=tier_info
        )
    return render_template("landing.html", tiers=SUBSCRIPTION_TIERS)


@app.route("/register", methods=["GET", "POST"])
def register():
    """User registration."""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        name = request.form.get("name", "").strip()

        if not email or not password:
            flash("Email and password are required.", "danger")
            return render_template("register.html")

        if len(password) < 6:
            flash("Password must be at least 6 characters.", "danger")
            return render_template("register.html")

        # Check if user exists
        if get_user_by_email(email):
            flash("Email already registered. Please login.", "warning")
            return redirect(url_for('login'))

        # Create user
        password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
        user_id = create_user(email, password_hash, name)

        if user_id > 0:
            user_data = get_user_by_id(user_id)
            login_user(User(user_data))
            flash(f"Welcome to QuantBot, {name or email}!", "success")
            return redirect(url_for('index'))
        else:
            flash("Registration failed. Please try again.", "danger")

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """User login."""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user_data = get_user_by_email(email)
        if user_data and bcrypt.check_password_hash(user_data['password_hash'], password):
            login_user(User(user_data))
            next_page = request.args.get('next')
            flash("Logged in successfully!", "success")
            return redirect(next_page or url_for('index'))
        else:
            flash("Invalid email or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    """User logout."""
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for('index'))


# ============== Search Routes ==============

@app.route("/search", methods=["POST"])
@login_required
def search():
    """Perform a job search."""
    # Check search limit
    tier_info = SUBSCRIPTION_TIERS.get(current_user.subscription_tier, SUBSCRIPTION_TIERS['free'])
    if not check_and_update_search_limit(current_user.id, current_user.subscription_tier):
        flash(f"You've reached your daily limit of {tier_info['searches_per_day']} searches. Upgrade to Pro for unlimited!", "warning")
        return redirect(url_for('pricing'))

    role = request.form.get("role", "Quantitative Analyst")
    location = request.form.get("location", "")
    experience = request.form.get("experience", "any")
    keywords = request.form.get("keywords", "")

    results = bot.search_jobs(
        role=role,
        location=location,
        experience=experience,
        keywords=keywords
    )

    # Save jobs and log search
    for job in results.get("jobs", []):
        job["source"] = "web_search"
        save_job(job)

    log_search(current_user.id, role, location, keywords, len(results.get("jobs", [])))

    searches_used = get_user_search_count(current_user.id)

    return render_template(
        "results.html",
        results=results,
        search_params={
            "role": role,
            "location": location,
            "experience": experience,
            "keywords": keywords
        },
        searches_used=searches_used,
        tier_info=tier_info
    )


# ============== Alert Routes ==============

@app.route("/alerts", methods=["GET", "POST"])
@login_required
def alerts():
    """Manage job alerts."""
    tier_info = SUBSCRIPTION_TIERS.get(current_user.subscription_tier, SUBSCRIPTION_TIERS['free'])

    if request.method == "POST":
        if not tier_info.get('alerts'):
            flash("Alerts are a Pro feature. Upgrade to enable!", "warning")
            return redirect(url_for('pricing'))

        role = request.form.get("role")
        location = request.form.get("location", "")
        keywords = request.form.get("keywords", "")
        experience = request.form.get("experience", "any")

        create_alert(current_user.email, role, location, keywords, experience, current_user.id)
        flash(f"Alert created for {role}!", "success")
        return redirect(url_for('alerts'))

    user_alerts = get_user_alerts(user_id=current_user.id)

    return render_template(
        "alerts.html",
        alerts=user_alerts,
        roles=bot.ROLE_OPTIONS,
        experience_levels=bot.EXPERIENCE_LEVELS,
        tier_info=tier_info
    )


@app.route("/alerts/delete/<int:alert_id>", methods=["POST"])
@login_required
def delete_alert_route(alert_id):
    """Delete an alert."""
    if delete_alert(alert_id, current_user.id):
        flash("Alert deleted.", "success")
    else:
        flash("Could not delete alert.", "danger")
    return redirect(url_for('alerts'))


# ============== Job Boards ==============

@app.route("/boards")
def job_boards():
    """List of job boards."""
    return render_template(
        "boards.html",
        job_boards=JOB_BOARDS,
        top_firms=TOP_FIRMS
    )


# ============== Pricing & Stripe ==============

@app.route("/pricing")
def pricing():
    """Pricing page."""
    return render_template(
        "pricing.html",
        tiers=SUBSCRIPTION_TIERS,
        stripe_key=STRIPE_PUBLISHABLE_KEY
    )


@app.route("/create-checkout-session", methods=["POST"])
@login_required
def create_checkout_session():
    """Create Stripe checkout session."""
    tier = request.form.get("tier", "pro")
    price_id = STRIPE_PRICE_PRO if tier == "pro" else STRIPE_PRICE_TEAM

    if not price_id or not STRIPE_SECRET_KEY:
        flash("Payment system not configured yet.", "warning")
        return redirect(url_for('pricing'))

    try:
        # Create or get Stripe customer
        if current_user.stripe_customer_id:
            customer_id = current_user.stripe_customer_id
        else:
            customer = stripe.Customer.create(email=current_user.email)
            customer_id = customer.id
            update_user_subscription(current_user.id, current_user.subscription_tier, customer_id)

        # Create checkout session
        session = stripe.checkout.Session.create(
            customer=customer_id,
            payment_method_types=['card'],
            line_items=[{'price': price_id, 'quantity': 1}],
            mode='subscription',
            success_url=url_for('payment_success', _external=True) + '?session_id={CHECKOUT_SESSION_ID}',
            cancel_url=url_for('pricing', _external=True),
        )

        return redirect(session.url)

    except Exception as e:
        flash(f"Error creating checkout: {str(e)}", "danger")
        return redirect(url_for('pricing'))


@app.route("/payment-success")
@login_required
def payment_success():
    """Handle successful payment."""
    session_id = request.args.get('session_id')

    if session_id:
        try:
            session = stripe.checkout.Session.retrieve(session_id)
            subscription = stripe.Subscription.retrieve(session.subscription)

            # Determine tier from price
            tier = 'pro'
            if subscription.items.data[0].price.id == STRIPE_PRICE_TEAM:
                tier = 'team'

            update_user_subscription(
                current_user.id,
                tier,
                session.customer,
                session.subscription
            )

            flash(f"Welcome to QuantBot {tier.title()}! Enjoy unlimited searches.", "success")

        except Exception as e:
            flash("Payment received but there was an issue updating your account. Please contact support.", "warning")

    return redirect(url_for('index'))


@app.route("/webhook", methods=["POST"])
def stripe_webhook():
    """Handle Stripe webhooks."""
    payload = request.get_data()
    sig_header = request.headers.get('Stripe-Signature')

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, STRIPE_WEBHOOK_SECRET)
    except Exception as e:
        return jsonify({'error': str(e)}), 400

    # Handle subscription events
    if event['type'] == 'customer.subscription.deleted':
        subscription = event['data']['object']
        # Find user and downgrade
        # (In production, store customer_id mapping)

    return jsonify({'status': 'success'})


# ============== API Routes ==============

@app.route("/api/search", methods=["POST"])
@login_required
def api_search():
    """API endpoint for job search."""
    if not check_and_update_search_limit(current_user.id, current_user.subscription_tier):
        return jsonify({"error": "Search limit reached", "upgrade_url": url_for('pricing')}), 429

    data = request.get_json()

    results = bot.search_jobs(
        role=data.get("role", "Quantitative Analyst"),
        location=data.get("location", ""),
        experience=data.get("experience", "any"),
        keywords=data.get("keywords", "")
    )

    return jsonify(results)


if __name__ == "__main__":
    print(f"""
    ╔═══════════════════════════════════════════════════════════╗
    ║   QuantBot Web Interface                                  ║
    ║   Running at http://{HOST}:{PORT}                          ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    app.run(host=HOST, port=PORT, debug=DEBUG)
