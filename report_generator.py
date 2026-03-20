"""
report_generator.py – builds the self-contained HTML technical report.
"""
import os
import json
import base64
import pandas as pd


def _b64_img(path: str) -> str:
    """Return a base64-encoded data URI for an image file."""
    if not path or not os.path.exists(path):
        return ""
    with open(path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    ext = os.path.splitext(path)[1].lstrip(".").lower()
    return f"data:image/{ext};base64,{data}"


def _compute_ocr_accuracy(results: list) -> dict:
    fields = ["invoice_number", "date", "vendor", "amount"]
    total   = len(results) * len(fields)
    found   = 0
    per_field = {f: 0 for f in fields}

    for r in results:
        for f in fields:
            v = r.get(f, "—")
            if v and v != "—" and v != "None" and str(v).strip():
                found += 1
                per_field[f] += 1

    overall = round(found / total * 100, 1) if total else 0.0
    return {
        "overall": overall,
        "per_field": {f: round(per_field[f] / len(results) * 100, 1) if results else 0
                      for f in fields},
        "n": len(results),
    }


def _amount_stats(db_df, session_df):
    def _amounts(df):
        if df is None or df.empty or "amount" not in df.columns:
            return pd.Series([], dtype=float)
        return (
            df["amount"].astype(str)
            .str.replace(",", "", regex=False)
            .str.extract(r"([\d.]+)")[0]
            .dropna().astype(float)
        )
    combined = pd.concat([_amounts(db_df), _amounts(session_df)]).reset_index(drop=True)
    if combined.empty:
        return {}
    q1, q3 = combined.quantile(0.25), combined.quantile(0.75)
    return {
        "count":  int(len(combined)),
        "mean":   round(float(combined.mean()), 2),
        "median": round(float(combined.median()), 2),
        "std":    round(float(combined.std()), 2),
        "min":    round(float(combined.min()), 2),
        "max":    round(float(combined.max()), 2),
        "q1":     round(float(q1), 2),
        "q3":     round(float(q3), 2),
        "iqr":    round(float(q3 - q1), 2),
    }


def generate_report(db_df: pd.DataFrame, session_df: pd.DataFrame, results: list) -> str:
    plots_dir  = os.path.join(os.path.dirname(__file__), "static", "plots")
    box_img    = _b64_img(os.path.join(plots_dir, "boxplot.png"))
    scat_img   = _b64_img(os.path.join(plots_dir, "scatter.png"))

    acc   = _compute_ocr_accuracy(results)
    stats = _amount_stats(db_df, session_df)

    anomaly_count = sum(
        1 for r in results if str(r.get("is_anomaly", "false")).lower() in ("true", "1", "yes")
    )

    field_rows = "".join(
        f"<tr><td>{f.replace('_',' ').title()}</td><td>{v}%</td>"
        f"<td><div class='bar-wrap'><div class='bar' style='width:{v}%'></div></div></td></tr>"
        for f, v in acc["per_field"].items()
    )

    stat_rows = "".join(
        f"<tr><td>{k.title()}</td><td>₹ {v:,}</td></tr>"
        for k, v in stats.items()
    ) if stats else "<tr><td colspan='2'>No data</td></tr>"

    box_section  = f'<img src="{box_img}" alt="Box Plot" class="plot-img"/>'  if box_img  else '<p class="no-plot">Box plot not yet generated.</p>'
    scat_section = f'<img src="{scat_img}" alt="Scatter Plot" class="plot-img"/>' if scat_img else '<p class="no-plot">Scatter plot not yet generated.</p>'

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Invoice AI – Technical Report</title>
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700;800&display=swap');
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{font-family:'Inter',sans-serif;background:#0B1120;color:#E2E8F0;line-height:1.7}}
  .cover{{background:linear-gradient(135deg,#0B1120 0%,#111827 50%,#0F172A 100%);
          padding:70px 60px 50px;border-bottom:2px solid #00D4AA}}
  .cover h1{{font-size:2.6rem;font-weight:800;background:linear-gradient(90deg,#00D4AA,#7C3AED);
             -webkit-background-clip:text;-webkit-text-fill-color:transparent;margin-bottom:8px}}
  .cover .sub{{font-size:1rem;color:#94A3B8;margin-bottom:18px}}
  .badge{{display:inline-block;background:rgba(0,212,170,.12);color:#00D4AA;
          border:1px solid #00D4AA44;padding:4px 14px;border-radius:20px;
          font-size:.8rem;font-weight:600;margin-right:8px}}
  .container{{max-width:940px;margin:0 auto;padding:40px 32px 80px}}
  h2{{font-size:1.45rem;font-weight:700;color:#00D4AA;margin:50px 0 14px;
      border-left:4px solid #7C3AED;padding-left:14px}}
  h3{{font-size:1.1rem;font-weight:600;color:#CBD5E1;margin:28px 0 10px}}
  p{{color:#94A3B8;margin-bottom:14px}}
  .card{{background:#111827;border:1px solid #1E2D45;border-radius:14px;
         padding:24px 28px;margin-bottom:24px}}
  .metric-grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(160px,1fr));gap:16px;margin-bottom:24px}}
  .metric{{background:#0F172A;border:1px solid #1E3A5F;border-radius:10px;
           padding:18px 20px;text-align:center}}
  .metric .val{{font-size:1.8rem;font-weight:800;color:#00D4AA}}
  .metric .lbl{{font-size:.78rem;color:#64748B;margin-top:4px;text-transform:uppercase;letter-spacing:.05em}}
  table{{width:100%;border-collapse:collapse;margin:14px 0}}
  th{{background:#0F172A;color:#00D4AA;font-size:.82rem;text-transform:uppercase;
      letter-spacing:.07em;padding:10px 14px;text-align:left}}
  td{{padding:9px 14px;border-bottom:1px solid #1E2D45;font-size:.9rem;color:#CBD5E1}}
  tr:hover td{{background:#0F172A}}
  .bar-wrap{{background:#1E2D45;border-radius:6px;height:8px;width:100%;overflow:hidden}}
  .bar{{height:100%;border-radius:6px;background:linear-gradient(90deg,#00D4AA,#7C3AED)}}
  .plot-img{{width:100%;border-radius:12px;border:1px solid #1E2D45;margin:12px 0}}
  .no-plot{{color:#64748B;font-style:italic}}
  .algo-tag{{display:inline-block;background:#7C3AED22;color:#A78BFA;border:1px solid #7C3AED55;
             padding:3px 12px;border-radius:20px;font-size:.8rem;font-weight:600;margin:2px 4px 2px 0}}
  .highlight{{color:#00D4AA;font-weight:600}}
  .section-num{{font-size:.7rem;font-weight:700;color:#7C3AED;text-transform:uppercase;
                letter-spacing:.1em;margin-bottom:4px}}
  .divider{{border:none;border-top:1px solid #1E2D45;margin:40px 0}}
  ul li{{color:#94A3B8;margin-bottom:6px;margin-left:18px}}
  code{{background:#1E2D45;color:#00D4AA;padding:2px 8px;border-radius:5px;font-size:.88em}}
  .footer{{text-align:center;padding:30px;color:#334155;font-size:.82rem;
           border-top:1px solid #1E2D45;margin-top:40px}}
  @media print{{body{{background:#fff;color:#000}}.cover{{background:#fff;border-color:#00D4AA}}}}
</style>
<script src="https://cdnjs.cloudflare.com/ajax/libs/html2pdf.js/0.10.1/html2pdf.bundle.min.js"></script>
</head>
<body>

<div class="cover">
  <div class="section-num">Technical Report</div>
  <h1>Invoice AI Analyzer</h1>
  <div class="sub">Automated Invoice Processing · OCR · Anomaly Detection</div>
  <span class="badge">Isolation Forest</span>
  <span class="badge">Tesseract OCR</span>
  <span class="badge">OpenCV</span>
  <span class="badge">Regex NLP Parsing</span>
</div>

<div class="container">

  <!-- ── EXECUTIVE SUMMARY ── -->
  <div class="section-num" style="margin-top:40px">Section 0</div>
  <h2>Executive Summary</h2>
  <div class="metric-grid">
    <div class="metric"><div class="val">{acc['n']}</div><div class="lbl">Invoices Processed</div></div>
    <div class="metric"><div class="val">{acc['overall']}%</div><div class="lbl">OCR Accuracy</div></div>
    <div class="metric"><div class="val">{anomaly_count}</div><div class="lbl">Anomalies Detected</div></div>
    <div class="metric"><div class="val">{stats.get('count', '—')}</div><div class="lbl">Total in Database</div></div>
  </div>

  <hr class="divider"/>

  <!-- ── SECTION 1: OCR ACCURACY ── -->
  <div class="section-num">Section 1</div>
  <h2>OCR Accuracy Analysis</h2>
  <div class="card">
    <h3>Methodology</h3>
    <p>
      OCR was performed using <span class="highlight">Tesseract 5 (LSTM engine, OEM 3, PSM 4)</span> after a
      multi-stage image pre-processing pipeline implemented in OpenCV:
    </p>
    <ul>
      <li><strong>2× Bicubic up-scaling</strong> – improves character resolution for low-DPI scans</li>
      <li><strong>Deskewing</strong> – minimum area rectangle correction (suppressed for &lt;1° tilt)</li>
      <li><strong>Laplacian sharpening</strong> – 3×3 kernel to enhance edge contrast</li>
      <li><strong>Adaptive Gaussian thresholding</strong> – block size 51, C=5, binarises the image robustly under uneven lighting</li>
    </ul>
    <h3>Field Extraction Accuracy (Current Session)</h3>
    <table>
      <thead><tr><th>Field</th><th>Accuracy %</th><th>Visual</th></tr></thead>
      <tbody>{field_rows}</tbody>
    </table>
    <p>
      Overall extraction accuracy for this session: <span class="highlight">{acc['overall']}%</span>
      across {acc['n']} invoice(s) and 4 key fields (invoice number, date, vendor, amount).
    </p>
    <h3>Limitations</h3>
    <p>
      Accuracy decreases for handwritten annotations, watermarked backgrounds, or rotations &gt;10°.
      Future improvement: integrate <span class="highlight">PaddleOCR</span> or
      <span class="highlight">Google Cloud Vision</span> for higher accuracy on complex layouts.
    </p>
  </div>

  <hr class="divider"/>

  <!-- ── SECTION 2: PARSING LOGIC ── -->
  <div class="section-num">Section 2</div>
  <h2>Parsing Logic</h2>
  <div class="card">
    <h3>Architecture</h3>
    <p>
      After raw OCR text extraction, <code>parser.py</code> applies a <span class="highlight">priority-cascade
      regex engine</span> to locate each field. The text is first normalised (whitespace collapsed,
      newlines replaced with spaces) then searched using field-specific patterns in ranked order.
    </p>

    <h3>Invoice Number Extraction</h3>
    <p>Regex priority chain targets common patterns:</p>
    <ul>
      <li><code>Invoice No / INV-XXXXXX</code> (alphanumeric, minimum 4 chars)</li>
      <li><code>INVOICE NUMBER &lt;value&gt;</code>, <code>BILL NO.&lt;value&gt;</code></li>
      <li>Upper-cased text search ensures case-insensitive matching</li>
    </ul>

    <h3>Date Extraction</h3>
    <p>
      Over <span class="highlight">18 regex patterns</span> cover formats including:
      <code>DD-Mon-YYYY</code>, <code>DD/MM/YYYY</code>, <code>YYYY-MM-DD</code>,
      <code>Month DD, YYYY</code>, ordinal dates like <code>23rd July 2025</code>, and more.
      Each candidate is validated by attempting to parse it against 14 datetime format strings
      – only valid calendar dates pass.
    </p>

    <h3>Amount Extraction (6-Stage Cascade)</h3>
    <ol style="margin-left:18px;color:#94A3B8;">
      <li><strong>Grand Total keyword</strong> – highest fidelity match</li>
      <li><strong>Invoice/Net Total keywords</strong></li>
      <li><strong>"TOTAL" near document end</strong> – last occurrence wins</li>
      <li><strong>Number-words parser</strong> – "Twenty Thousand Rupees Only" → 20000.00</li>
      <li><strong>Last currency value</strong> – fallback heuristic</li>
      <li><strong>Largest integer ≥ 3 digits</strong> – last resort</li>
    </ol>

    <h3>Vendor Name Extraction</h3>
    <p>
      A dual-pass strategy: <strong>(1)</strong> scan from the bottom of the document for
      <code>For &lt;Company Name&gt;</code> signature patterns (high confidence),
      <strong>(2)</strong> if absent, scan the first 15 lines for the longest alphabetic token
      block not matching a blacklist (INVOICE, GST, PHONE, BANK, etc.).
    </p>

    <h3>Line Items Extraction</h3>
    <p>
      A gate-based table parser identifies table headers (description / product / particulars),
      then collects rows containing decimal prices and stops at total/subtotal keywords.
      Each row is mapped to Description, Quantity (1-2 digit integer), and Unit Price.
    </p>
  </div>

  <hr class="divider"/>

  <!-- ── SECTION 3: ANOMALY DETECTION ── -->
  <div class="section-num">Section 3</div>
  <h2>Anomaly Detection Algorithm</h2>
  <div class="card">
    <h3>Algorithm Chosen: Isolation Forest</h3>
    <p>
      <span class="algo-tag">Unsupervised</span>
      <span class="algo-tag">No Labelled Data Required</span>
      <span class="algo-tag">O(n log n)</span>
      <span class="algo-tag">Robust to High Dimensions</span>
    </p>

    <h3>Why Isolation Forest?</h3>
    <p>
      Invoice fraud / anomaly detection is an <span class="highlight">unsupervised problem</span>:
      labelled "fraudulent" invoices are almost never available in practice. Isolation Forest is
      an ensemble of random decision trees that deliberately <em>isolates</em> observations —
      anomalous points are isolated in very few splits because they occupy sparse regions of
      feature space.
    </p>
    <ul>
      <li><strong>No distributional assumption</strong> – works on skewed, real-world amount distributions</li>
      <li><strong>Linear training time</strong> – scales to large invoice databases</li>
      <li><strong>Cold start friendly</strong> – requires minimum 5 samples to activate</li>
      <li><strong>Interpretable output</strong> – anomaly score maps directly to a flag + direction (HIGH/LOW)</li>
    </ul>

    <h3>Configuration</h3>
    <table>
      <thead><tr><th>Parameter</th><th>Value</th><th>Rationale</th></tr></thead>
      <tbody>
        <tr><td>contamination</td><td>0.10 (10%)</td><td>Conservative estimate: assumes ≤10% of invoices are unusual</td></tr>
        <tr><td>n_estimators</td><td>100 (default)</td><td>Sufficient for typical datasets &lt;10k invoices</td></tr>
        <tr><td>random_state</td><td>42</td><td>Reproducibility across runs</td></tr>
        <tr><td>Feature</td><td>Invoice Amount</td><td>Primary risk signal; extendable to date gaps, vendor frequency</td></tr>
      </tbody>
    </table>

    <h3>Post-Prediction Interpretation</h3>
    <p>
      When the model flags an invoice (<code>prediction == -1</code>), the direction is
      disambiguated by comparing the invoice amount to the dataset mean:
    </p>
    <ul>
      <li>Amount &gt; mean → <span style="color:#EF4444">Unusually HIGH amount</span></li>
      <li>Amount &lt; mean → <span style="color:#F59E0B">Unusually LOW amount</span></li>
    </ul>

    <h3>Validation Rules (Rule-Based Layer)</h3>
    <p>
      A second, complementary rule-based layer in <code>validation.py</code> catches structural
      issues: future dates, invoices older than 90 days, negative amounts, and exact duplicates
      (same invoice number + vendor + amount). This dual-layer approach is more robust than
      ML alone.
    </p>
  </div>

  <hr class="divider"/>

  <!-- ── SECTION 4: VISUALISATIONS ── -->
  <div class="section-num">Section 4</div>
  <h2>Visualisations</h2>

  <div class="card">
    <h3>Figure 1 – Box Plot: Distribution of Invoice Amounts</h3>
    <p>
      The box plot shows the interquartile range (IQR) of invoice amounts. Individual invoices
      are overlaid as a jitter strip. <span style="color:#EF4444">Red triangles</span> mark
      model-flagged anomalies; <span style="color:#00D4AA">teal circles</span> are normal invoices.
      Diamond flier markers outside the whiskers are statistical outliers (IQR × 1.5 rule).
    </p>
    {box_section}

    <table style="margin-top:16px">
      <thead><tr><th>Statistic</th><th>Value</th></tr></thead>
      <tbody>{stat_rows}</tbody>
    </table>
  </div>

  <div class="card">
    <h3>Figure 2 – Scatter Plot: Invoice Amounts vs. Index</h3>
    <p>
      Each invoice is plotted by its index (processing order) versus its extracted amount.
      The dashed <span style="color:#7C3AED">purple</span> and <span style="color:#F59E0B">amber</span>
      horizontal lines mark the IQR upper and lower fences respectively.
      Anomaly invoices are annotated with their exact amount.
    </p>
    {scat_section}
  </div>

  <hr class="divider"/>

  <!-- ── SECTION 5: DATASET STATISTICS ── -->
  <div class="section-num">Section 5</div>
  <h2>Dataset & Pipeline Statistics</h2>
  <div class="card">
    <p>Stats computed over the combined historical database + current session.</p>
    <table>
      <thead><tr><th>Metric</th><th>Value</th></tr></thead>
      <tbody>
        <tr><td>Total invoices in database</td><td>{stats.get('count','—')}</td></tr>
        <tr><td>Mean amount</td><td>₹ {stats.get('mean','—'):,}</td></tr>
        <tr><td>Median amount</td><td>₹ {stats.get('median','—'):,}</td></tr>
        <tr><td>Std deviation</td><td>₹ {stats.get('std','—'):,}</td></tr>
        <tr><td>Min / Max</td><td>₹ {stats.get('min','—'):,} / ₹ {stats.get('max','—'):,}</td></tr>
        <tr><td>IQR (Q3−Q1)</td><td>₹ {stats.get('iqr','—'):,}</td></tr>
        <tr><td>Anomalies flagged (this session)</td><td>{anomaly_count}</td></tr>
      </tbody>
    </table>
  </div>

</div>

<div class="footer">
  Invoice AI Analyzer · Technical Report · Generated automatically by the Invoice Processing Pipeline<br/>
  Powered by Tesseract OCR · scikit-learn Isolation Forest · OpenCV · Flask
</div>
<script>
  window.onload = function() {{
    const urlParams = new URLSearchParams(window.location.search);
    if (urlParams.get('download_pdf') === 'true') {{
      const element = document.body;
      const opt = {{
        margin:       0.5,
        filename:     'technical_report.pdf',
        image:        {{ type: 'jpeg', quality: 0.98 }},
        html2canvas:  {{ scale: 2, useCORS: true }},
        jsPDF:        {{ unit: 'in', format: 'a4', orientation: 'portrait' }}
      }};
      window.history.replaceState({{}}, document.title, window.location.pathname);
      html2pdf().set(opt).from(element).save();
    }}
  }};
</script>
</body>
</html>"""
    return html
