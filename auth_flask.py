import os
import config
import auth_db
import security
import validators
import nikiforos_i18n
import email_messages
import unimportant_feature
import central_intelligence
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from exceptions import DatabaseError, SecurityError, InputError, OopsMyFaultError, NotFound, APIError


from exceptions import EmailFailureError, SecurityError

app = Flask(__name__)
app.secret_key = config.FLASK_SECRET_KEY
app.config["SESSION_COOKIE_DOMAIN"] = config.SESSION_COOKIE_DOMAIN
app.config["SESSION_COOKIE_SECURE"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

nikiforos_i18n.init_app(app)

PUBLIC_ENDPOINTS = {"auth",
                    "check_email",
                    "send_verification_token",
                    "verify_email",
                    "register_username",
                    "register_password",
                    "recover_password",
                    "log_in",
                    "prove_account_ownership",
                    "change_password",
                    "invitation",
                    "sign_up",
                    "who_told_you_you_can_fish_here",
                    "state",
                    "landing_page",
                    "monitor_service_health",
                    "static"
                    }


@app.errorhandler(SecurityError)
def security_error(e):
    app.logger.error(e)
    flash("Κάτι πήγε στραβά🥸", "error")
    return redirect(url_for("auth"))


@app.errorhandler(DatabaseError)
def database_error(e):
    app.logger.error(e)
    flash("Κάτι πήγε στραβά🥸", "error")
    return redirect(url_for("auth"))


@app.errorhandler(InputError)
def input_error(e):
    flash(str(e), "error")
    return redirect(url_for("auth"))


@app.errorhandler(NotFound)
def not_found(e):
    flash(str(e), "error")
    return redirect(url_for("auth"))


@app.errorhandler(EmailFailureError)
def email_failure_error(e):
    app.logger.error(e)
    flash(str(e), "error")
    return redirect(url_for("auth"))


@app.errorhandler(404)
def page_not_found(e):
    return render_template("personalserver404.html")


@app.before_request
def protect_routes():
    if request.endpoint in PUBLIC_ENDPOINTS:
        return

    if request.endpoint is None:
        return

    if request.endpoint not in PUBLIC_ENDPOINTS and not session.get("user_id"):
        return redirect(url_for("auth"))



@app.context_processor
def context_processor():
    theme = central_intelligence.fetch_theme()
    github, email, content = central_intelligence.fetch_landing_page_info()
    return {"theme": theme,
            "github": github,
            "email": email,
            "content": content
            }


@app.route("/auth/monitor_service_health")
def monitor_service_health():
    return jsonify("OK"), 200


@app.route("/auth", methods=["GET"])
def auth():

    if session.get("user_id"):
        return redirect(url_for("home_index"))

    flask_sessions_path = os.getenv("FLASK_SESSIONS_PATH", f"/home/ego/Auth/flask_sessions/")
    os.makedirs(flask_sessions_path, exist_ok=True)
    return render_template("nikiforos_auth.html")


@app.route("/")
def follow_me():
    return redirect(url_for("auth"))


@app.route("/landing_page")
def landing_page():
    return render_template("nikiforos_landing_page.html")


@app.route("/home")
def home_index():

    if not session.get("user_id"):
        return redirect(url_for("auth"))

    ip_address = request.headers.get("CF-Connecting-IP", request.remote_addr) # Unimportant step. Removing it does not
    try:                                                                      # break anything at all.
        fun_fact, weather_message, weather_data = unimportant_feature.call_apis(ip_address)
    except APIError as e:
        app.logger.exception(e)
        fun_fact, weather_message, weather_data = (None, None, None)

    return render_template("nikiforos_home.html",
                           fun_fact=fun_fact,
                           weather_message=weather_message,
                           weather_data=weather_data
                           )


@app.route("/sign_up", methods=["POST"])
def sign_up():

    if not session.get("invitation"):
        return redirect(url_for("who_told_you_you_can_fish_here"))

    try:
        data = request.form
        users_email_address = data["users_email_address"]
        username = data["username"]
        pending_user_id = auth_db.register_user_info(users_email_address, username)

        session["pending_user_id"] = pending_user_id
        return redirect(url_for("register_password"))

    except EmailFailureError as e:
        flash(str(e), "error")
        return redirect(url_for("auth"))


@app.route("/who_told_you_you_can_fish_here")
def who_told_you_you_can_fish_here():
    if session.get("user_id") or session.get("invitation"):
        return redirect(url_for("auth"))
    return render_template("TreyTaylor403.html")


@app.route("/state", methods=["POST"])
def state():
    try:
        if session.get("user_id") or session.get("invitation"):
            return redirect(url_for("auth"))

        input_invitation_password = request.form.get("invitation_password", "")

        if input_invitation_password.strip() == "":
            flash("Password is required.", "error")
            return redirect(url_for("who_told_you_you_can_fish_here"))

        stored_invitation_password = auth_db.fetch_invitation_code()
        security.invitation_password_check(input_invitation_password, stored_invitation_password)
        session["invitation"] = True
        flash("You are now member of the crew Tractor.", "success")
        return redirect(url_for("auth"))

    except InputError:
        flash("Hit the road dude... This aint no state server. This is private server.", "error")
        return redirect(url_for("who_told_you_you_can_fish_here"))


@app.route("/register_password", methods=["GET", "POST"])
def register_password():
    try:
        if request.method == "GET":
            return render_template("nikiforos_password_registration.html")

        pending_user_id = session.get("pending_user_id")
        if not pending_user_id:
            return redirect(url_for("auth"))

        data = request.form
        password = data.get("password")
        password_check = data.get("password_check")

        validators.check_password_format(password)

        if password_check != password:
            raise InputError("Passwords do not match.")

        auth_db.register_password(pending_user_id, password)
        return redirect(url_for("verify_email"))

    except InputError as e:
        flash(str(e), "error")
        return redirect(url_for("register_password"))
    except EmailFailureError as e:
        flash(str(e), "error")
        return redirect(url_for("auth"))
    except OopsMyFaultError:
        raise
    except SecurityError:
        raise
    except Exception as e:
        raise DatabaseError(str(e))




@app.route("/verify_email", methods=["GET", "POST"])
def verify_email():

    try:
        if request.method == "GET":
            return render_template("nikiforos_email_verification.html")

        if not session.get("pending_user_id"):
            return redirect(url_for("auth"))

        data = request.form
        token_input = data["token_input"]

        auth_db.check_token(session.get("pending_user_id"), token_input, "REGISTRATION")

        session.pop("pending_user_id", None)
        flash("Ο λογαριασμός σου δημιουργήθηκε. Μπορείς να συνδεθείς.", "success")
        return redirect(url_for("auth"))
    except InputError as e:
        flash(str(e))
        return redirect(url_for("verify_email"))

@app.route("/recover_password", methods=["GET", "POST"])
def recover_password():
    try:
        if request.method == "GET":
            return render_template("nikiforos_auth.html")
        data = request.form
        session["email"] = data["users_email_address"]

        user_id = auth_db.fetch_user_id_with_email(data["users_email_address"])

        email_messages.send_verification_token(user_id, session["email"], "RECOVERY")

        session["recovery_id"] = user_id
        flash("If there is an account with this email a verification code has been sent.", "success")
        return redirect(url_for("prove_account_ownership"))
    except NotFound:
        session.pop("recovery_id", None)
        flash("If there is an account with this email a verification code has been sent.", "success")
        return redirect(url_for("prove_account_ownership"))


@app.route("/prove_account_ownership", methods=["GET", "POST"])
def prove_account_ownership():
    try:
        if request.method == "GET":
            return render_template("nikiforos_proof_of_account_ownership.html")
        if not session.get("email"):
            return redirect(url_for("auth"))

        data = request.form
        token_input = data["token_input"]
        user_id = session.get("recovery_id")
        if not user_id:
            flash("Invalid or expired token", "error")
            return redirect(url_for("prove_account_ownership"))

        auth_db.check_token(user_id, token_input, "RECOVERY")

        session["email_verified"] = True
        session["recovery_email"] = session["email"]
        return redirect(url_for("change_password"))
    except InputError as e:
        flash(str(e), "error")
        return redirect(url_for("prove_account_ownership"))


@app.route("/change_password", methods=["GET", "POST"])
def change_password():

    try:
        if request.method == "GET":
            return render_template("nikiforos_password_change.html")

        if not session.get("user_id"):
            if session.get("email_verified") is not True or session.get("email") != session.get("recovery_email"):
                return redirect(url_for("auth"))

        data = request.form
        new_password = data["password"]
        new_password_check = data["password_check"]

        if new_password_check != new_password:
            flash("Οι κωδικοί δεν ταιριάζουν", "error")
            return redirect(url_for("change_password"))

        if not session.get("user_id"):
            result = auth_db.update_password(session["recovery_id"], new_password)
        else:
            result = auth_db.update_password(session["user_id"], new_password)
        if result is not True:
            flash(result[1], "error")
            return redirect(url_for("change_password"))

        session.pop("email_verified", None)
        session.pop("recovery_email", None)
        session.pop("email", None)
        session.pop("recovery_id", None)

        if not session.get("user_id"):
            flash("Ο κωδικός σου άλλαξε. Μπορείς να συνδεθείς.", "success")
            return redirect(url_for("auth"))

        flash("Ο κωδικός σου άλλαξε.", "success")
        return redirect(url_for("home_index"))

    except InputError as e:
        flash(str(e), "error")
        return redirect(url_for("change_password"))


@app.route("/log_in", methods=["POST"])
def log_in():
    data = request.form
    email_address = data["email_address"]
    password = data["password"]
    user_id = auth_db.authenticate(email_address, password)
    session.clear()
    session["user_id"] = user_id
    if auth_db.check_if_is_admin(user_id):
        session["is_admin"] = True

    if session.get("is_admin"):
        flash("Καλώς όρισες μέγα δημιουργέ!👋🏻", "success")
    else:
        flash("Καλώς όρισες!👋🏻", "success")
    return redirect(url_for("home_index"))


@app.route("/log_out", methods=["GET", "POST"])
def log_out():
    session.clear()
    return redirect(url_for("auth"))


@app.route("/delete_account", methods=["POST"])
def delete_account():
    user_id = session.get("user_id")
    auth_db.delete_user(user_id)
    session.clear()
    flash("Ο λογαριασμός σου διαγράφηκε.😢", "success")
    return redirect(url_for("auth"))


@app.route("/api/admin/return_user_count", methods=["GET"])
def return_user_count():
    count = auth_db.fetch_registered_users_count()
    return jsonify({"user_count": count})


@app.route("/api/admin/check_if_is_admin", methods=["GET"])
def check_if_is_admin():
    user_id = session.get("user_id")
    if not auth_db.check_if_user_exists(user_id):
        return jsonify({"is_admin": False}), 404
    if not auth_db.check_if_is_admin(user_id):
        return jsonify({"is_admin": False}), 403
    return jsonify({"is_admin": True}), 200


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
