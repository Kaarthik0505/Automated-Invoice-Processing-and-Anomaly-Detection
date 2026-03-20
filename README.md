# Automated Invoice Processing and Anomaly Detection

## Project Overview
This project simulates a real-world scenario for an Accounts Payable (AP) department by automating the ingestion of invoice documents, extracting structured data, and applying machine learning to flag suspicious activities or data errors.

## Problem Statement Compliance Check

Here is a breakdown of how the current codebase satisfies the requirements outlined in the Problem Statement (PS):

### 1. Optical Character Recognition (OCR) Pipeline
- **Image Pre-processing**: ✅ **Satisfied** in `preprocessing.py`. Implements image upscaling, grayscale conversion, deskewing, Gaussian blur, and Otsu's thresholding (binarization) using OpenCV.
- **Text Extraction**: ✅ **Satisfied** in `invoice_pipeline.py`. PyTesseract is used to extract raw text from the pre-processed images. *(Note: Instead of a standalone `ocr_engine.py`, the OCR logic is directly integrated into the main pipeline).*

### 2. Information Extraction & Structuring
- **Parsing Logic**: ✅ **Satisfied** in `parser.py`. Heavy utilization of Regular Expressions (RegEx) to extract Invoice Number, Date, Vendor Name, Total Amount, and Line Item Details (Description, Quantity, Unit Price).
- **Data Structure**: ✅ **Satisfied** in `invoice_pipeline.py`. The extracted text is structured and exported as a Pandas DataFrame, where every row represents a unique invoice, and saved to `invoice_database.csv`.

### 3. Rule-Based Validation
- **Mathematical Integrity**: ✅ **Satisfied** in `validation.py`. Checks if the sum of `Quantity * Unit Price` for line items matches the invoice grand total.
- **Date Logic**: ✅ **Satisfied** in `validation.py`. Flags future dates and dates older than 90 days.

### 4. Anomaly & Fraud Detection (Data Science Task)
- **Statistical Analysis**: ✅ **Satisfied** in `anomaly_detector.py`. Calculates Z-scores for invoice amounts per vendor to identify outliers.
- **Unsupervised Learning**: ✅ **Satisfied** in `anomaly_detector.py`. Utilizes an `IsolationForest` model to detect multivariate anomalies based on features like amount, number of line items, total quantity, and average unit price.
- **Duplicate Detection**: ✅ **Satisfied** in `anomaly_detector.py`. Uses `rapidfuzz` to fuzzy match the vendor name, invoice number, and amounts checking for duplicate payments.

### Deliverables Status
1. **The Codebase**: Most modules outline in the prompt are present (`preprocessing.py`, `parser.py`, `anomaly_detector.py`). The OCR portion is handled within `invoice_pipeline.py`.
2. **The Output Dataset**: Addressed via `invoice_database.csv`, which stores rows of invoices along with the mandatory `is_anomaly` and `anomaly_reason` columns.
3. **Technical Report**: Handled programmatically via `report_generator.py` and `visualizations.py` which are present in the directory and generate the requested PDF reports and plots.

---

## Technical Stack & Libraries
- **Language**: Python 3.x
- **Computer Vision & OCR**: OpenCV (`cv2`), Tesseract-OCR (`pytesseract`)
- **Data Manipulation**: Pandas, NumPy
- **Machine Learning**: Scikit-Learn (`IsolationForest`)
- **Text Processing**: Regular Expressions (`re`), RapidFuzz

## Getting Started
1. Install dependencies listed in `requirements.txt`:
   ```bash
   pip install -r requirements.txt
   ```
2. Ensure [Tesseract-OCR](https://github.com/tesseract-ocr/tesseract) is installed on your system and its path is configured in `invoice_pipeline.py`.
3. Run the processing components:
   - For web interface: `python app.py`
   - For CLI processing: `python invoice_pipeline.py`
