import re
import json

def load_patterns():

    try:
        with open("patterns.json", "r") as f:
            return json.load(f)
    except:
        return {}

def normalize(text):
    text = text.replace("\n", " ")
    
    # NEW: Fix weird OCR dashes (em-dash, en-dash, tilde)
    text = text.replace("—", "-").replace("–", "-").replace("~", "-")
    
    text = re.sub(r'\s+', ' ', text)
    return text


# ---------------------------
# INVOICE NUMBER (STRICT)
# ---------------------------
import re

def extract_invoice_number(text):
    """
    Extract invoice number from text.
    Handles:
        - Standard INV-123
        - INV-DUP-001 / INV_ABC-12 style
        - Plain numbers (3-6 digits)
    """

    text_upper = text.upper()

    # ========================
    # Primary patterns
    # ========================
    patterns = [
        r'(INV-?\d{3,})',                          # INV-123
        r'Invoice\s*No\.?\s*[-:]?\s*(INV-?\d+)',  # Invoice No: INV-123
        r'INV\s*[-:]?\s*(\d+)',                    # INV-123
        r'INVOICE\s*NO\.?\s*[:\-]?\s*(INV-?\d+)',
        r'INVOICE\s*NUMBER\s*[:\-]?\s*(INV-?\d+)',
        r'BILL\s*NO\.?\s*[:\-]?\s*([A-Z0-9\-]+)',

        # ✅ New pattern: INV-DUP-001, INV_ABC-12 etc.
        r'(INV[-_][A-Z]+[-_]\d{2,6})',
        # ✅ Updated pattern to catch long dynamic strings
        r'(INV[-_A-Z0-9]+[-_]\d{1,6})',
    ]

    for pattern in patterns:
        match = re.search(pattern, text_upper)
        if match:
            value = match.group(1)
            if len(value) > 1:
                return value

    # ========================
    # Fallback: Plain numeric invoice number
    # ========================
    # Look for 3-6 digit number not part of date/amount
    numeric_matches = re.findall(r'\b\d{3,6}\b', text_upper)
    if numeric_matches:
        # Return the first reasonable numeric value
        return numeric_matches[0]

    # Nothing matched
    return None


# ---------------------------
# DATE (MULTI FORMAT)
# ---------------------------
import re
from datetime import datetime

def extract_date(text):

    text_upper = text.upper()

    # =========================
    # PRIORITY 1: Keywords
    # =========================
    patterns = [

    # Existing patterns
    r'(?:Date)\s*[:.\-]?\s*(\d{1,2}[-/\s][A-Za-z]{3}[-/\s]\d{4})',
    r'INVOICE\s*DATE\s*[:\-]?\s*([0-9]{1,2}[-/\s][A-Z]{3}[-/\s][0-9]{2,4})',
    r'DATE\s*[:\-]?\s*([0-9]{1,2}[-/\s][A-Z]{3}[-/\s][0-9]{2,4})',
    r'DATED\s*[:\-]?\s*([0-9]{1,2}[-/\s][A-Z]{3}[-/\s][0-9]{2,4})',

    r'INVOICE\s*DATE\s*[:\-]?\s*([0-9]{1,2}[-/][0-9]{1,2}[-/][0-9]{2,4})',
    r'DATE\s*[:\-]?\s*([0-9]{1,2}[-/][0-9]{1,2}[-/][0-9]{2,4})',

    r'([0-9]{1,2}\s+[A-Z]{3}\s+[0-9]{4})',


    # ✅ NEW PATTERN 1: Oct 07, 2024
    r'([A-Z]{3,9}\s+[0-9]{1,2},\s*[0-9]{4})',

    # ✅ NEW PATTERN 2: 07 Oct, 2024
    r'([0-9]{1,2}\s+[A-Z]{3,9},\s*[0-9]{4})',

    r'([0-9]{1,2}[-][A-Z]{3}[-][0-9]{2,4})',

    # 23/07/2025, 23/7/25
    r'([0-9]{1,2}/[0-9]{1,2}/[0-9]{2,4})',

    # 23.07.2025
    r'([0-9]{1,2}\.[0-9]{1,2}\.[0-9]{4})',

    # 2025-07-23
    r'([0-9]{4}-[0-9]{1,2}-[0-9]{1,2})',

    # 2025/07/23
    r'([0-9]{4}/[0-9]{1,2}/[0-9]{1,2})',

    # 07/23/2025
    r'([0-9]{1,2}/[0-9]{1,2}/[0-9]{4})',

    # 07-23-2025
    r'([0-9]{1,2}-[0-9]{1,2}-[0-9]{4})',

    # 23 Jul 2025
    r'([0-9]{1,2}\s+[A-Z]{3}\s+[0-9]{4})',

    # 23 July 2025
    r'([0-9]{1,2}\s+[A-Z]{4,9}\s+[0-9]{4})',

    # July 23, 2025
    r'([A-Z]{3,9}\s+[0-9]{1,2},\s*[0-9]{4})',

    # 23 July, 2025
    r'([0-9]{1,2}\s+[A-Z]{4,9},\s*[0-9]{4})',

    # Oct 07, 2024
    r'([A-Z]{3,9}\s+[0-9]{1,2},\s*[0-9]{4})',

    # 07 Oct, 2024
    r'([0-9]{1,2}\s+[A-Z]{3,9},\s*[0-9]{4})',

    # July 23rd, 2025
    r'([A-Z]{3,9}\s+[0-9]{1,2}(?:ST|ND|RD|TH),\s*[0-9]{4})',

    # 23rd July 2025
    r'([0-9]{1,2}(?:ST|ND|RD|TH)\s+[A-Z]{3,9}\s+[0-9]{4})',


]

    for pattern in patterns:

        match = re.search(pattern, text_upper)

        if match:

            date_str = match.group(1)

            if validate_date(date_str):
                return date_str

    return None


def validate_date(date_str):

    formats = [

    "%d-%b-%Y",
    "%d-%b-%y",

    "%d/%m/%Y",
    "%d/%m/%y",

    "%d.%m.%Y",

    "%Y-%m-%d",
    "%Y/%m/%d",

    "%m/%d/%Y",
    "%m-%d-%Y",

    "%d %b %Y",
    "%d %B %Y",

    "%b %d, %Y",
    "%B %d, %Y",

    "%d %b, %Y",
    "%d %B, %Y",

]

    for fmt in formats:
        try:
            datetime.strptime(date_str, fmt)
            return True
        except:
            pass

    return False


# ---------------------------
# AMOUNT (STRICT GRAND TOTAL)
# ---------------------------

# Number words dictionary
number_words = {
    "ZERO": 0, "ONE": 1, "TWO": 2, "THREE": 3, "FOUR": 4,
    "FIVE": 5, "SIX": 6, "SEVEN": 7, "EIGHT": 8, "NINE": 9,
    "TEN": 10, "ELEVEN": 11, "TWELVE": 12, "THIRTEEN": 13,
    "FOURTEEN": 14, "FIFTEEN": 15, "SIXTEEN": 16,
    "SEVENTEEN": 17, "EIGHTEEN": 18, "NINETEEN": 19,
    "TWENTY": 20, "THIRTY": 30, "FORTY": 40,
    "FIFTY": 50, "SIXTY": 60, "SEVENTY": 70,
    "EIGHTY": 80, "NINETY": 90,
    "HUNDRED": 100, "THOUSAND": 1000, "LAKH": 100000
}


def words_to_number(words):

    words = words.upper().replace("RUPEES", "").replace("ONLY", "")
    tokens = words.split()

    total = 0
    current = 0

    for word in tokens:

        if word not in number_words:
            continue

        value = number_words[word]

        if value == 100 or value == 1000 or value == 100000:
            current *= value
        else:
            current += value

        if value >= 1000:
            total += current
            current = 0

    total += current

    return total


def extract_amount(text):

    text_upper = text.upper()

    # =========================
    # PRIORITY 1: GRAND TOTAL keyword (most specific)
    # =========================
    patterns = [
        r'TOTAL\s*AMOUNT\s*DUE[:\s]+([\d,]+\.?\d{0,2})',  # New pattern
        r'GRAND\s*TOTAL[:\s]+([\d,]+\.?\d{0,2})',
        r'GRAND\s+TOTAL\s+([\d,]+\.?\d{0,2})',
        r'TOTAL[:\s]+([\d,]+\.?\d{0,2})(?=\s*$)',  # At end of line
        r'INVOICE\s*TOTAL[:\s]+([\d,]+\.?\d{0,2})',
        r'TOTAL\s*AMOUNT[:\s]+([\d,]+\.?\d{0,2})',
        r'NET\s*AMOUNT[:\s]+([\d,]+\.?\d{0,2})',
        r'AMOUNT\s*PAYABLE[:\s]+([\d,]+\.?\d{0,2})',
        r'BALANCE\s*DUE[:\s]+([\d,]+\.?\d{0,2})',
    ]

    for pattern in patterns:
        match = re.search(pattern, text_upper)
        if match:
            amount_str = match.group(1)
            # Try to convert and format
            try:
                amount_float = float(amount_str.replace(",", ""))
                if amount_float > 0:
                    return f"{amount_float:.2f}"
            except:
                pass


    # =========================
    # PRIORITY 2: TOTAL anywhere (take last occurrence)
    # =========================
    total_matches = re.findall(
        r'(?:^|\s)TOTAL(?:\s+|[:\-])([\d,]+\.?\d{0,2})',
        text_upper,
        re.MULTILINE
    )

    if total_matches:
        try:
            last_total = total_matches[-1]
            amount_float = float(last_total.replace(",", ""))
            if amount_float > 0:
                return f"{amount_float:.2f}"
        except:
            pass


    # =========================
    # PRIORITY 3: Sum of line items if visible
    # =========================
    # Look for pattern: Amount column with multiple values
    amounts = re.findall(r'(?:Rs\.?\s*|₹\s*)?(\d{1,4}(?:,\d{3})*(?:\.\d{2})?)', text_upper)
    
    if amounts and len(amounts) >= 3:
        # Try last amount (usually grand total when items listed above)
        try:
            last_amount = amounts[-1]
            amount_float = float(last_amount.replace(",", ""))
            if amount_float > 0:
                return f"{amount_float:.2f}"
        except:
            pass


    # =========================
    # PRIORITY 4: Convert words to number
    # =========================
    words_match = re.search(
        r'TOTAL\s+IN\s+WORDS\s*\n?([A-Z\s]+)',
        text_upper
    )

    if words_match:

        amount_words = words_match.group(1)

        number = words_to_number(amount_words)

        if number > 0:
            return f"{number:,.2f}"
    
    # Fallback for missing "TOTAL" keyword
    rupees_match = re.search(r'([A-Z\s]+RUPEES\s+ONLY)', text_upper)
    
    if rupees_match:
        amount_words = rupees_match.group(1)
        number = words_to_number(amount_words)
        
        if number > 0:
            return f"{number:,.2f}"


    # =========================
    # PRIORITY 5: Largest numeric amount (usually grand total)
    # =========================
    amounts = re.findall(r'([\d,]+\.?\d{0,2})', text_upper)

    if amounts:
        try:
            amounts_float = [float(a.replace(",", "")) for a in amounts]
            amounts_float = [a for a in amounts_float if a > 10]  # Filter tiny numbers
            
            if amounts_float:
                max_amount = max(amounts_float)
                return f"{max_amount:,.2f}"
        except:
            pass


    # =========================
    # PRIORITY 6: Last currency value in document
    # =========================
    amounts = re.findall(r'([\d,]+\.?\d{0,2})', text_upper)

    if amounts:
        try:
            last_amount = amounts[-1]
            amount_float = float(last_amount.replace(",", ""))
            if amount_float > 0:
                return f"{amount_float:.2f}"
        except:
            pass


    return None


# ---------------------------
# VENDOR (FIRST BIG TEXT BLOCK)
# ---------------------------
def extract_vendor(text):
    # NEW: Priority 1 - Look for signature from the bottom up!
    # NEW: Priority 1 - Look for signature from the bottom up!
    for line in reversed(text.split('\n')):
        match = re.search(r'For\s+([A-Za-z\s&]+)', line, re.IGNORECASE)
        if match:
            vendor_name = match.group(1).strip().upper()
            # Ignore false positives
            if "RECIPIENT" not in vendor_name and "SMALL BUSINESSES" not in vendor_name:
                return match.group(1).strip()

    lines = text.split("\n")
    # ... keep your existing blacklist logic below this ...

    blacklist = [
        "INVOICE",
        "GST",
        "PHONE",
        "ADDRESS",
        "PAN",
        "EMAIL",
        "WEB",
        "BANK",
        "TOTAL",
        "AMOUNT",
    ]

    for line in lines[:15]:

        line_clean = line.strip()

        if len(line_clean) < 4:
            continue

        if any(word in line_clean.upper() for word in blacklist):
            continue

        # must contain letters
        if re.search(r'[A-Z]{3,}', line_clean.upper()):
            return re.sub(r'[^A-Z\s&]', '', line_clean.upper()).strip()

    return None


def extract_line_items(text):
    import re
    line_items = []
    lines = [l.strip() for l in text.split("\n") if l.strip()]

    # Keywords to ignore or stop at
    stop_signals = ["total", "subtotal", "amount in words", "bank", "signature", "terms"]
    header_keywords = ["description", "product", "particulars", "item"]
    
    table_started = False

    for line in lines:
        lower_line = line.lower()
        
        # 1. Start the gate if we see a header
        if any(k in lower_line for k in header_keywords):
            table_started = True
            continue

        # 2. Stop the gate if we hit the footer
        if any(sig in lower_line for sig in stop_signals):
            # Only stop if it's a clear total line, not a 'Total Tax' header
            if re.search(r'[\d,]+\.\d{2}', line):
                break

        # 3. TRIGGER: A row is valid if it has a long text string AND a price
        # We search the whole page, but prioritize after the table starts
        has_price = re.search(r'[\d,]+\.\d{2}', line)
        
        if has_price:
            # Extract Description (Longest alpha-string)
            text_blobs = re.findall(r'[A-Za-z\s]{5,}', line)
            # Remove noisy keywords
            clean_blobs = [t for t in text_blobs if t.strip().upper() not in 
                           ["NOS", "PCS", "UNIT", "TOTAL", "AMOUNT", "PRICE", "RATE", "CGST", "SGST", "IGST", "TAX"]]
            
            if not clean_blobs: continue
            description = max(clean_blobs, key=len).strip()

            # Filter out address lines or dates that look like prices
            if any(x in description.lower() for x in ["street", "lane", "road", "date", "invoice"]):
                continue

            # Extract Numbers
            numeric_part = line.replace(description, '')
            all_numbers = re.findall(r'[\d,]+(?:\.\d+)?', numeric_part)
            
            if not all_numbers: continue

            # --- MAPPING ---
            # Unit Price: The first decimal number
            decimal_nums = [n for n in all_numbers if "." in n]
            unit_price = decimal_nums[0] if decimal_nums else all_numbers[-1]

            # Quantity: Look for a 1-2 digit integer
            qtys = [n for n in all_numbers if n.isdigit() and 1 <= int(n) < 100]
            quantity = qtys[0] if qtys else "1"

            # Final check: Don't add if description is just 'Tax' or 'Subtotal'
            if len(description) > 3 and "tax" not in description.lower():
                line_items.append({
                    "Description": description,
                    "Quantity": quantity,
                    "Unit Price": unit_price
                })

    return line_items


# ---------------------------
# MAIN FUNCTION
# ---------------------------
def parse_invoice(text):

    clean = normalize(text)

    vendor = extract_vendor(text)

    # remove duplicate OCR words
    if vendor:
        vendor = " ".join(dict.fromkeys(vendor.split()))

    return {
        "invoice_number": extract_invoice_number(clean),
        "date": extract_date(clean),
        "vendor": vendor,
        "amount": extract_amount(clean),
        "line_items": extract_line_items(text)
    }