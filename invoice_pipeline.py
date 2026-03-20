import pytesseract
import pandas as pd
import os
import gc
import ast
from preprocessing import preprocess_image
from parser import parse_invoice
from validation import validate_invoice
from anomaly_detector import train_model, detect_anomaly
from anomaly_detector import is_duplicate_fuzzy  # add this line

# ─────────────────────────────────────────────────────────────────
# DATA STRUCTURE REQUIREMENT:
# The output MUST be converted into a structured format (Pandas DataFrame)
# where EVERY ROW represents a UNIQUE INVOICE.
#
# Each invoice record contains:
#   - invoice_number: Unique invoice identifier (INV-XXXX format)
#   - date: Invoice date in structured format
#   - vendor: Vendor/Company name
#   - amount: Total invoice amount
#   - line_items: List of line item details (Description, Quantity, Unit Price)
#   - is_valid: Boolean validation status
#   - is_anomaly: Boolean anomaly detection flag
#   - anomaly_reason: Reason for anomaly (if detected)
# ─────────────────────────────────────────────────────────────────


# Tesseract path (Windows)
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

DATABASE_FILE = "invoice_database.csv"

# ----------------------------------
# LOAD DATABASE
# ----------------------------------
def load_database():
    if os.path.exists(DATABASE_FILE):
        df = pd.read_csv(DATABASE_FILE)
        
        # FIX: Safely convert string representations of lists back to Python lists
        if "line_items" in df.columns:
            df["line_items"] = df["line_items"].apply(
                lambda x: ast.literal_eval(x) if isinstance(x, str) and x.strip().startswith('[') else x
            )
        return df
    else:
        return pd.DataFrame(
        columns=[
                "invoice_number", "date", "vendor", "amount", "line_items",
                "is_valid", "is_anomaly", "anomaly_reason", "z_score", # <-- ADDED HERE
                "date_check", "amount_check", "duplicate_fuzzy"
            ]
    )


# ----------------------------------
# SAVE DATABASE
# ----------------------------------
def save_database(df):

    df.to_csv(DATABASE_FILE, index=False)


# ----------------------------------
# OCR STEP
# ----------------------------------
def extract_text(image_path):

    processed_image = preprocess_image(image_path)

    config = r"--oem 3 --psm 4 -l eng"

    ocr_text = pytesseract.image_to_string(
        processed_image,
        config=config
    )

    return ocr_text


# ----------------------------------
# MAIN PIPELINE
# ----------------------------------
def process_invoice(image_path, save_to_db=True):

    print("\n--- Processing Invoice ---")

    if save_to_db:
        database = load_database()
    else:
        database = pd.DataFrame(
            columns=[
                "invoice_number", "date", "vendor", "amount", "line_items",
                "is_valid", "is_anomaly", "anomaly_reason", "z_score", # <-- ADDED HERE
                "date_check", "amount_check", "duplicate_fuzzy"
            ]
        )

    # OCR
    text = extract_text(image_path)

    '''print("\n--- OCR TEXT ---\n")
    print(text)
    print("\n-----------------\n")'''

    # PARSER
    invoice_data = parse_invoice(text)

    invoice_data["amount"] = float(str(invoice_data.get("amount", 0)).replace(",", ""))

    print("\nParsed Data:")
    print(invoice_data)

    

    # VALIDATION
    validation_result = validate_invoice(
        invoice_data,
        database
    )

    print("\nValidation Result:")
    print(validation_result)

    # Merge validation results into invoice_data
    invoice_data["is_valid"] = validation_result["is_valid"]
    invoice_data["date_check"] = validation_result.get("date_check", "—")
    invoice_data["amount_check"] = validation_result.get("amount_check", "—")

    # FUZZY DUPLICATE CHECK
    fuzzy_duplicate = is_duplicate_fuzzy(invoice_data, database)
    invoice_data["duplicate_fuzzy"] = fuzzy_duplicate
    if fuzzy_duplicate:
        invoice_data["is_valid"] = False

    
   # -----------------------------
    # ANOMALY DETECTION
    # -----------------------------
    z_score_val = None  # Default to None

    if fuzzy_duplicate:
        anomaly = True
        anomaly_reason = "Duplicate invoice detected (fuzzy match)"

    elif not invoice_data["is_valid"]:
        anomaly = False
        anomaly_reason = "Skipped (invoice validation invalid)"

    elif not database.empty:
        model, trained_df = train_model(database)
        # Unpack the 3 variables returned by our updated function
        anomaly, anomaly_reason, z_score_val = detect_anomaly(
            model,
            trained_df,
            invoice_data
        )
    else:
        anomaly = False
        anomaly_reason = "Not enough data"

    # Save flags to dictionary
    invoice_data["is_anomaly"] = anomaly
    invoice_data["anomaly_reason"] = anomaly_reason
    
    # Save the formatted Z-score cleanly
    if z_score_val is not None:
        invoice_data["z_score"] = round(z_score_val, 2)
    else:
        invoice_data["z_score"] = "—"

    # SAVE TO DATABASE
    if save_to_db:
        database = pd.concat(
            [database, pd.DataFrame([invoice_data])],
            ignore_index=True
        )

        save_database(database)

    print("\nInvoice saved to database")

    # Clean up to free memory
    gc.collect()

    return invoice_data


# ----------------------------------
# RUN
# ----------------------------------
if __name__ == "__main__":

    result = process_invoice("01_valid_tech.png")

    print("\nFINAL RESULT:")
    print(result)