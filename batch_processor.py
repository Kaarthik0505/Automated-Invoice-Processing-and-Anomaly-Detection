import os
import pandas as pd
from invoice_pipeline import process_invoice
from anomaly_detector import train_model, detect_anomaly

# ------------------------------
# CONFIGURATION
INPUT_FOLDER = "invoices_images"
OUTPUT_FILE = "batch_results.csv"

# ------------------------------
def process_folder(folder_path):
    results = []

    invoice_files = [
        os.path.join(folder_path, f)
        for f in os.listdir(folder_path)
        if f.lower().endswith(".png")
    ]

    if not invoice_files:
        print("No invoice images found in the folder!")
        return

    print(f"Found {len(invoice_files)} invoice images. Processing...")

    for invoice_path in invoice_files:

        filename = os.path.basename(invoice_path)

        print(f"\nProcessing: {filename}")

        try:
            result = process_invoice(invoice_path, save_to_db=True)

            print("\nFINAL RESULT:")
            print(result)

            results.append(result)

        except Exception as e:
            print(f"Error processing {invoice_path}: {str(e)}")

    df = pd.DataFrame(results)

    # ------------------------------
    # TRAIN MODEL
    model, df = train_model(df)

    # ------------------------------
    # RUN ANOMALY DETECTION
    updated_results = []

    for _, row in df.iterrows():
        invoice_data = row.to_dict()

        anomaly, reason, z_score_val = detect_anomaly(model, df, invoice_data)

        invoice_data["is_anomaly"] = anomaly
        invoice_data["anomaly_reason"] = reason

        updated_results.append(invoice_data)

    df = pd.DataFrame(updated_results)

    # ------------------------------
    # Save to CSV
    df.to_csv(OUTPUT_FILE, index=False)
    print(f"\n✅ Batch processing complete. Results saved to '{OUTPUT_FILE}'")

# ------------------------------
if __name__ == "__main__":
    process_folder(INPUT_FOLDER)