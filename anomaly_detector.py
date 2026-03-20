import pandas as pd
from sklearn.ensemble import IsolationForest
from rapidfuzz import fuzz

MODEL = None

def calculate_total_qty(items):
    if not isinstance(items, list): return 0
    try:
        return sum([float(item.get("Quantity", 0)) for item in items])
    except (ValueError, TypeError):
        return 0

def calculate_avg_price(items):
    if not isinstance(items, list) or len(items) == 0: return 0
    try:
        return sum([float(item.get("Unit Price", 0)) for item in items]) / len(items)
    except (ValueError, TypeError):
        return 0

# -----------------------------
# TRAIN MODEL (MULTIVARIATE)
# -----------------------------
def train_model(df):
    global MODEL

    # FIX: Only train the model on clean, non-anomalous historical data!
    if "is_anomaly" in df.columns:
        df = df[df["is_anomaly"] == False]

    if df is None or df.empty or len(df) < 5:
        return None, df

    df = df.copy()

    # Number of line items
    df["num_line_items"] = df["line_items"].apply(lambda x: len(x) if isinstance(x, list) else 0)

    # Total quantity per invoice
    df["total_qty"] = df["line_items"].apply(calculate_total_qty)

    # Average unit price
    df["avg_unit_price"] = df["line_items"].apply(calculate_avg_price)

    # Drop rows with missing amount
    df = df.dropna(subset=["amount"])
    if df.empty or len(df) < 5:
        return None, df

    features = ["amount", "num_line_items", "total_qty", "avg_unit_price"]
    X = df[features]

    # FIX: Lower contamination so it doesn't force false positives on small datasets
    MODEL = IsolationForest(
        contamination=0.02, 
        random_state=42
    )
    MODEL.fit(X)

    return MODEL, df



# -----------------------------
# Z-SCORE CHECK PER VENDOR
# -----------------------------
def z_score_check(df, invoice_data, threshold=3):
    vendor = invoice_data.get("vendor")
    
    if "is_anomaly" in df.columns:
        vendor_df = df[(df["vendor"] == vendor) & (df["is_anomaly"] == False)]
    else:
        vendor_df = df[df["vendor"] == vendor]

    if vendor_df.empty:
        return False, None

    mean = vendor_df["amount"].mean()
    std = vendor_df["amount"].std()
    
    if pd.isna(std) or len(vendor_df) < 2 or std == 0:
        return False, None

    # Calculate Z-score
    z = (invoice_data["amount"] - mean) / std
    
    # Return the boolean AND the raw Z-score number
    if abs(z) > threshold:
        return True, z
        
    return False, z


# -----------------------------
# FUZZY DUPLICATE CHECK
# -----------------------------
def is_duplicate_fuzzy(invoice_data, df, threshold=97):

    try:
        new_amount = float(str(invoice_data.get("amount", 0)).replace(",", ""))
    except:
        new_amount = 0

    new_vendor = str(invoice_data.get("vendor", "")).lower()

    for _, row in df.iterrows():

        score = fuzz.ratio(
            str(invoice_data.get("invoice_number")),
            str(row.get("invoice_number"))
        )

        try:
            row_amount = float(row.get("amount", 0))
        except:
            row_amount = 0

        row_vendor = str(row.get("vendor", "")).lower()

        # stricter condition
        if (
            score >= threshold
            and row_vendor == new_vendor
            and abs(new_amount - row_amount) < 50
        ):
            return True

    return False


# -----------------------------
# DETECT ANOMALY
# -----------------------------
def detect_anomaly(model, df, invoice_data):
    if model is None or df.empty:
        return False, "Not enough data", None

    try:
        new_amount = float(str(invoice_data.get("amount", 0)).replace(",", ""))
        line_items = invoice_data.get("line_items", [])
        num_line_items = len(line_items) if isinstance(line_items, list) else 0
        total_qty = calculate_total_qty(line_items)
        avg_unit_price = calculate_avg_price(line_items)

        new_df = pd.DataFrame(
            [[new_amount, num_line_items, total_qty, avg_unit_price]],
            columns=["amount", "num_line_items", "total_qty", "avg_unit_price"]
        )

        prediction = model.predict(new_df)
        
        # Calculate Z-score so we can always return the number
        z_flag, z_val = z_score_check(df, invoice_data)

        # 1. Check ML Anomaly
        if prediction[0] == -1:
            vendor_df = df[df["vendor"] == invoice_data.get("vendor")]
            median = vendor_df["amount"].median() if not vendor_df.empty else df["amount"].median()
            reason = "Unusually HIGH amount" if new_amount > median else "Unusually LOW amount"
            return True, reason, z_val

        # 2. Check Z-Score Anomaly (Now uses clean High/Low text)
        if z_flag:
            reason = "Unusually HIGH amount" if z_val > 0 else "Unusually LOW amount"
            return True, reason, z_val

        return False, "Normal", z_val

    except Exception as e:
        return False, f"Error: {str(e)}", None