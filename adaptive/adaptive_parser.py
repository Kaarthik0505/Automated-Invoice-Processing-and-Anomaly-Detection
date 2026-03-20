import re


# ---------------------------------------------------
# MAIN LEARNING FUNCTION
# ---------------------------------------------------
def adaptive_learn_and_update(text, missing_fields, patterns):

    text_upper = text.upper()

    if "invoice_number" in missing_fields:
        learn_invoice_number(text_upper, patterns)

    if "date" in missing_fields:
        learn_date(text_upper, patterns)

    if "amount" in missing_fields:
        learn_amount(text_upper, patterns)

    if "vendor" in missing_fields:
        learn_vendor(text_upper, patterns)

    return patterns


# ---------------------------------------------------
# LEARN INVOICE NUMBER
# ---------------------------------------------------
def learn_invoice_number(text, patterns):

    match = re.search(r'\b[A-Z]{2,}[-/]?\d{2,}[-/]?\d*\b', text)

    if match:

        new_pattern = r'\b([A-Z]{2,}[-/]?\d{2,}[-/]?\d*)\b'

        patterns.setdefault("invoice_number", [])

        if new_pattern not in patterns["invoice_number"]:
            patterns["invoice_number"].append(new_pattern)
            print("Learned new invoice_number pattern.")


# ---------------------------------------------------
# LEARN DATE (MULTI FORMAT SUPPORT)
# ---------------------------------------------------
def learn_date(text, patterns):

    date_patterns = [

        r'\b\d{2}\.\d{2}\.\d{4}\b',        # 23.07.2025
        r'\b\d{4}/\d{2}/\d{2}\b',          # 2025/07/23
        r'\b\d{4}-\d{2}-\d{2}\b',          # 2025-07-23
        r'\b\d{1,2}\s+[A-Z]{3,9},\s+\d{4}\b',  # 07 OCT, 2024
        r'\b[A-Z]{3,9}\s+\d{1,2},\s+\d{4}\b',  # OCT 07, 2024
        r'\b\d{1,2}(ST|ND|RD|TH)?\s+[A-Z]{3,9}\s+\d{4}\b'  # 23RD JULY 2025

    ]

    for pattern in date_patterns:

        if re.search(pattern, text):

            capture_pattern = pattern.replace(r'\b', '')

            patterns.setdefault("date", [])

            if capture_pattern not in patterns["date"]:
                patterns["date"].append(f'({capture_pattern})')
                print("Learned new date pattern.")
            break


# ---------------------------------------------------
# LEARN AMOUNT
# ---------------------------------------------------
def learn_amount(text, patterns):

    match = re.search(r'\b\d{1,3}(?:,\d{3})*\.\d{2}\b', text)

    if match:

        new_pattern = r'\b(\d{1,3}(?:,\d{3})*\.\d{2})\b'

        patterns.setdefault("amount", [])

        if new_pattern not in patterns["amount"]:
            patterns["amount"].append(new_pattern)
            print("Learned new amount pattern.")


# ---------------------------------------------------
# LEARN VENDOR (FIRST STRONG TEXT BLOCK)
# ---------------------------------------------------
def learn_vendor(text, patterns):

    lines = text.split("\n")

    for line in lines[:20]:

        line = line.strip()

        if len(line) > 5 and re.search(r'[A-Z]{3,}', line):

            new_pattern = re.escape(line)

            patterns.setdefault("vendor", [])

            if new_pattern not in patterns["vendor"]:
                patterns["vendor"].append(f'({new_pattern})')
                print("Learned new vendor pattern.")

            break