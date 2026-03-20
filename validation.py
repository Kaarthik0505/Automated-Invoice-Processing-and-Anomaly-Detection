from datetime import datetime
import pandas as pd


# -----------------------------
# DATE VALIDATION
# -----------------------------
def validate_date(invoice_date):

    if invoice_date is None:
        return False, "Missing date"

    formats = [
        "%d-%b-%Y",
        "%d/%m/%Y",
        "%d %b %Y",
        "%b %d, %Y",
        "%d %b, %Y",
        "%Y-%m-%d",
        "%Y/%m/%d"
    ]

    parsed_date = None

    for fmt in formats:
        try:
            parsed_date = datetime.strptime(invoice_date, fmt)
            break
        except ValueError: # <-- Changed from bare except
            continue

    if parsed_date is None:
        return False, "Invalid date format"

    today = datetime.today()

    if parsed_date > today:
        return False, "Future date detected"

    if (today - parsed_date).days > 90:
        return False, "Invoice older than 90 days"

    return True, "Valid"


# -----------------------------
# AMOUNT + MATHEMATICAL CHECK
# -----------------------------
def validate_amount(invoice_data):

    amount = invoice_data.get("amount")

    if amount is None:
        return False, "Missing amount"

    try:
        value = float(str(amount).replace(",", ""))

        if value <= 0:
            return False, "Invalid amount"

        line_items = invoice_data.get("line_items", [])

        # Only validate totals if line items exist
        if line_items and len(line_items) > 0:

            calculated_total = 0

            for item in line_items:
                try:
                    qty = float(item.get("Quantity", 0))
                    price = float(item.get("Unit Price", 0))
                    calculated_total += qty * price
                except:
                    continue

            if calculated_total > 0 and round(calculated_total, 2) != round(value, 2):
                return False, f"Grand total mismatch (Expected {calculated_total})"

        return True, "Valid"

    except (ValueError, TypeError): # <-- Changed from bare except
        return False, "Invalid amount format"



# -----------------------------
# FULL VALIDATION PIPELINE
# -----------------------------
def validate_invoice(invoice_data, dataframe):

    results = {}

    date_valid, date_msg = validate_date(invoice_data.get("date"))
    amount_valid, amount_msg = validate_amount(invoice_data)

    results["date_check"] = date_msg
    results["amount_check"] = amount_msg
    

    # FINAL VALIDITY RULE
    if not date_valid or not amount_valid:
        results["is_valid"] = False
    else:
        results["is_valid"] = True

    return results
