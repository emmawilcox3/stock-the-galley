"""Application tier: Flask routes. Receives requests, calls logic/database, returns pages."""
import csv
import io
import os
from datetime import date

from dotenv import load_dotenv
from flask import Flask, Response, flash, jsonify, redirect, render_template, request, url_for

import database
import integrations
import logic

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")
if not app.secret_key:
    raise RuntimeError("SECRET_KEY is missing. Copy .env.example to .env and fill it in.")

database.init_db()


def _weather_context():
    """Fetch the forecast and turn it into a usage multiplier for the business logic."""
    forecast, error = integrations.get_forecast()
    if error:
        app.logger.warning("Weather unavailable: %s", error)
    multiplier = logic.weather_multiplier(forecast["high_f"] if forecast else None)
    return forecast, error, multiplier


@app.route("/")
def dashboard():
    forecast, weather_error, multiplier = _weather_context()
    items = logic.get_dashboard_data(multiplier)
    summary = logic.get_summary(items)
    return render_template("dashboard.html", items=items, summary=summary,
                           forecast=forecast, weather_error=weather_error,
                           multiplier=multiplier)


@app.route("/ingredients/new", methods=["GET", "POST"])
def new_ingredient():
    if request.method == "POST":
        data, errors = logic.validate_ingredient(request.form)
        if errors:
            for message in errors:
                flash(message, "error")
            return render_template("ingredient_form.html", form=request.form, ingredient_id=None)
        database.add_ingredient(data)
        flash(f"{data['name']} added to the galley!", "success")
        return redirect(url_for("dashboard"))
    return render_template("ingredient_form.html", form={}, ingredient_id=None)


@app.route("/ingredients/<int:ingredient_id>/edit", methods=["GET", "POST"])
def edit_ingredient(ingredient_id):
    row = database.get_ingredient(ingredient_id)
    if row is None:
        flash("That ingredient could not be found.", "error")
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        data, errors = logic.validate_ingredient(request.form)
        if errors:
            for message in errors:
                flash(message, "error")
            return render_template("ingredient_form.html", form=request.form,
                                   ingredient_id=ingredient_id)
        database.update_ingredient(ingredient_id, data)
        flash(f"{data['name']} updated.", "success")
        return redirect(url_for("dashboard"))
    return render_template("ingredient_form.html", form=dict(row), ingredient_id=ingredient_id)


@app.route("/log", methods=["GET", "POST"])
def log_stock():
    ingredients = database.get_all_ingredients()
    today = date.today().isoformat()

    if request.method == "POST":
        data, errors = logic.validate_movement(request.form)
        if not errors and database.get_ingredient(data["ingredient_id"]) is None:
            errors.append("That ingredient could not be found.")
        if errors:
            for message in errors:
                flash(message, "error")
            return render_template("log_stock.html", ingredients=ingredients,
                                   form=request.form, today=today)
        database.log_movement(data["ingredient_id"], data["kind"], data["quantity"],
                              data["log_date"], data["note"])
        verb = "Usage" if data["kind"] == "usage" else "Delivery"
        flash(f"{verb} logged. Stock levels updated.", "success")
        return redirect(url_for("dashboard"))

    return render_template("log_stock.html", ingredients=ingredients,
                           form={"log_date": today, "kind": "usage"}, today=today)


@app.route("/history")
def history():
    return render_template("history.html", movements=database.get_recent_movements(50))



@app.route("/reorder")
def reorder():
    forecast, weather_error, multiplier = _weather_context()
    items, total = logic.get_reorder_list(multiplier)
    groups = {}
    for item in items:
        groups.setdefault(item["supplier"], []).append(item)
    return render_template("reorder.html", groups=groups, total=total,
                           forecast=forecast, weather_error=weather_error)


def _safe_cell(value):
    """Stop spreadsheet formula injection: a cell starting with = + - @ could run as a formula in Excel."""
    text = str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@") else text


@app.route("/reorder.csv")
def reorder_csv():
    _, _, multiplier = _weather_context()
    items, total = logic.get_reorder_list(multiplier)

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["Supplier", "Ingredient", "Order Qty", "Unit", "Est. Cost ($)", "Days Left"])
    for item in sorted(items, key=lambda i: i["supplier"]):
        writer.writerow([_safe_cell(item["supplier"]), _safe_cell(item["name"]),
                         item["suggested_qty"], _safe_cell(item["unit"]),
                         item["est_cost"], item["days_left"]])
    writer.writerow(["TOTAL", "", "", "", total, ""])

    return Response(
        buffer.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename=galley-reorder-{date.today()}.csv"},
    )


@app.route("/api/draft-email", methods=["POST"])
def draft_email():
    """Called by JavaScript. The browser sends only a supplier name;
    quantities are recalculated here so the client can't tamper with them."""
    payload = request.get_json(silent=True) or {}
    supplier = str(payload.get("supplier", "")).strip()
    if not supplier:
        return jsonify(error="Choose a supplier first."), 400

    _, _, multiplier = _weather_context()
    items, _ = logic.get_reorder_list(multiplier)
    supplier_items = [i for i in items if i["supplier"] == supplier]
    if not supplier_items:
        return jsonify(error="Nothing needs ordering from that supplier."), 404

    text, error = integrations.draft_supplier_email(supplier, supplier_items)
    if text is None:
        app.logger.warning("AI draft failed: %s", error)
        return jsonify(
            email=integrations.template_email(supplier, supplier_items),
            warning="The AI service is unavailable, so here is a standard template instead.",
        )
    return jsonify(email=text)

@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", code=404,
                           message="That page drifted off the map."), 404


@app.errorhandler(500)
def server_error(error):
    return render_template("error.html", code=500,
                           message="Something went wrong below deck. Please try again."), 500


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "0") == "1")