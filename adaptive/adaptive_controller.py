import json
import os

from parser import parse_invoice
from adaptive_parser import adaptive_learn_and_update


PATTERN_FILE = "adaptive_patterns.json"


# ----------------------------------
# CHECK IF PARSE RESULT IS COMPLETE
# ----------------------------------
def is_complete(data):

    required_fields = [
        "invoice_number",
        "date",
        "vendor",
        "amount"
    ]

    missing = []

    for field in required_fields:
        if data.get(field) is None or data.get(field) == "":
            missing.append(field)

    return len(missing) == 0, missing


# ----------------------------------
# LOAD PATTERNS FILE
# ----------------------------------
def load_patterns():

    if not os.path.exists(PATTERN_FILE):
        return {}

    with open(PATTERN_FILE, "r") as f:
        return json.load(f)


# ----------------------------------
# SAVE PATTERNS FILE
# ----------------------------------
def save_patterns(patterns):

    with open(PATTERN_FILE, "w") as f:
        json.dump(patterns, f, indent=4)


# ----------------------------------
# MAIN ADAPTIVE PARSE FUNCTION
# ----------------------------------
def adaptive_parse(text):

    print("\nRunning main parser...\n")

    data = parse_invoice(text)

    complete, missing_fields = is_complete(data)

    # ----------------------------------
    # IF COMPLETE → RETURN IMMEDIATELY
    # ----------------------------------
    if complete:

        print("Main parser successful. No adaptive learning needed.\n")
        return data


    print("Missing fields detected:", missing_fields)
    print("Running adaptive learning...\n")

    # ----------------------------------
    # LOAD EXISTING PATTERNS
    # ----------------------------------
    patterns = load_patterns()

    # ----------------------------------
    # RUN ADAPTIVE LEARNING
    # ----------------------------------
    new_patterns = adaptive_learn_and_update(text, missing_fields, patterns)

    # ----------------------------------
    # SAVE UPDATED PATTERNS
    # ----------------------------------
    save_patterns(new_patterns)

    print("Patterns updated. Re-running main parser...\n")

    # ----------------------------------
    # RE-RUN MAIN PARSER
    # ----------------------------------
    improved_data = parse_invoice(text)

    return improved_data