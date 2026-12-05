"""Business logic: the calculations and decisions that make this more than a page of text."""
import math
from datetime import date

import database

# Tunable business rules in one place, so they're easy to explain and change.
USAGE_WINDOW_DAYS = 14    # how many days of history we average
SAFETY_BUFFER_DAYS = 2    # extra days of cushion before we call something "Running Low"
TARGET_COVER_DAYS = 7     # how many days of stock we want after a delivery arrives
HOT_DAY_F = 85            # temperature at which weather-sensitive items sell more
HOT_WEATHER_BOOST = 1.20  # +20% usage on hot days


def weather_multiplier(temp_f):
    """Turn a forecast temperature into a usage multiplier."""
    if temp_f is not None and temp_f >= HOT_DAY_F:
        return HOT_WEATHER_BOOST
    return 1.0


def analyze_ingredient(row, multiplier=1.0):
    """Take one ingredient from the database and compute everything the dashboard needs."""
    item = dict(row)

    # 1. Average daily usage from real history
    total_used = database.get_usage_total(item["id"], USAGE_WINDOW_DAYS)
    avg_daily = total_used / USAGE_WINDOW_DAYS

    # 2. Weather adjustment (only for items flagged weather-sensitive)
    if item["weather_sensitive"]:
        avg_daily *= multiplier

    # 3. How many days until we run out?
    if avg_daily > 0:
        days_left = round(item["current_stock"] / avg_daily, 1)
    else:
        days_left = None  # no usage data yet

    # 4. Status: compare days left to how long the supplier takes to deliver
    lead = item["lead_time_days"]
    if days_left is None:
        status, css = "No Data", "nodata"
    elif days_left <= lead:
        status, css = "Abandon Ship!", "critical"      # we'll run out before an order arrives
    elif days_left <= lead + SAFETY_BUFFER_DAYS or item["current_stock"] <= item["reorder_point"]:
        status, css = "Running Low", "warning"
    else:
        status, css = "Smooth Sailing", "ok"

    # 5. Suggested order: enough to cover the lead time plus a target cushion.
    #    Perishables are capped at their shelf life so we don't over-order and waste food.
    cover_days = TARGET_COVER_DAYS
    if item["shelf_life_days"]:
        cover_days = min(cover_days, item["shelf_life_days"])

    suggested = 0
    if status in ("Abandon Ship!", "Running Low"):
        target_stock = avg_daily * (lead + cover_days)
        suggested = max(0, math.ceil(target_stock - item["current_stock"]))

    # 6. Spoilage warning: more stock than we can use before it expires
    spoilage_risk = bool(
        item["shelf_life_days"] and days_left is not None and days_left > item["shelf_life_days"]
    )

    item.update(
        avg_daily_usage=round(avg_daily, 2),
        days_left=round(days_left, 1) if days_left is not None else None,
        status=status,
        status_class=css,
        suggested_qty=suggested,
        est_cost=round(suggested * item["cost_per_unit"], 2),
        spoilage_risk=spoilage_risk,
    )
    return item


def get_dashboard_data(multiplier=1.0):
    """Analyze every ingredient and sort so the most urgent ones come first."""
    analyzed = [analyze_ingredient(r, multiplier) for r in database.get_all_ingredients()]
    analyzed.sort(key=lambda i: (i["days_left"] is None, i["days_left"] or 0))
    return analyzed


def get_reorder_list(multiplier=1.0):
    """Only the items that need ordering, with totals."""
    items = [i for i in get_dashboard_data(multiplier) if i["suggested_qty"] > 0]
    total = round(sum(i["est_cost"] for i in items), 2)
    return items, total


def get_summary(items):
    """Counts for the dashboard header cards."""
    return {
        "total": len(items),
        "critical": sum(1 for i in items if i["status_class"] == "critical"),
        "warning": sum(1 for i in items if i["status_class"] == "warning"),
        "ok": sum(1 for i in items if i["status_class"] == "ok"),
    }


# ---------- Validation (server side) ----------
def _number(form, field, label, errors, minimum=0, maximum=100000, as_int=False, required=True):
    """Read a number from the form; add a friendly error message if it's bad."""
    raw = (form.get(field) or "").strip()
    if raw == "":
        if required:
            errors.append(f"{label} is required.")
        return None
    try:
        value = int(raw) if as_int else float(raw)
    except ValueError:
        errors.append(f"{label} must be a number.")
        return None
    if value < minimum or value > maximum:
        errors.append(f"{label} must be between {minimum} and {maximum}.")
        return None
    return value


def validate_ingredient(form):
    """Returns (clean_data, errors). If errors is empty, clean_data is safe to save."""
    errors = []
    text = {}
    for field, label, max_len in [("name", "Name", 60), ("category", "Category", 40),
                                  ("unit", "Unit", 20), ("supplier", "Supplier", 60)]:
        value = (form.get(field) or "").strip()
        if not value:
            errors.append(f"{label} is required.")
        elif len(value) > max_len:
            errors.append(f"{label} must be {max_len} characters or fewer.")
        text[field] = value

    data = dict(text)
    data["current_stock"] = _number(form, "current_stock", "Current stock", errors)
    data["reorder_point"] = _number(form, "reorder_point", "Reorder point", errors)
    data["lead_time_days"] = _number(form, "lead_time_days", "Lead time", errors,
                                     maximum=60, as_int=True)
    data["cost_per_unit"] = _number(form, "cost_per_unit", "Cost per unit", errors)
    data["shelf_life_days"] = _number(form, "shelf_life_days", "Shelf life", errors,
                                      minimum=1, maximum=365, as_int=True, required=False)
    data["weather_sensitive"] = 1 if form.get("weather_sensitive") else 0
    return data, errors


def validate_movement(form):
    """Validate a usage/delivery log. Returns (clean_data, errors)."""
    errors = []
    kind = form.get("kind", "")
    if kind not in ("usage", "delivery"):
        errors.append("Choose whether this is usage or a delivery.")

    ingredient_id = _number(form, "ingredient_id", "Ingredient", errors, minimum=1, as_int=True)
    quantity = _number(form, "quantity", "Quantity", errors, minimum=0.01)

    log_date = (form.get("log_date") or "").strip()
    try:
        parsed = date.fromisoformat(log_date)
        if parsed > date.today():
            errors.append("Date cannot be in the future.")
    except ValueError:
        errors.append("Please enter a valid date.")

    note = (form.get("note") or "").strip()[:200]
    return {"kind": kind, "ingredient_id": ingredient_id, "quantity": quantity,
            "log_date": log_date, "note": note}, errors