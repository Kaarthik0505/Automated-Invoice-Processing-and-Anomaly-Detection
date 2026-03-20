/* ════════════════════════════════════════════
   Invoice AI – app.js
   Handles: upload, drag-drop, process, table,
            CSV download, report actions, toasts
   ════════════════════════════════════════════ */

'use strict';

// ── DOM references
const uploadZone      = document.getElementById('upload-zone');
const fileInput       = document.getElementById('file-input');
const fileList        = document.getElementById('file-list');
const fileCountLabel  = document.getElementById('file-count-label');
const fileChips       = document.getElementById('file-chips');
const clearFilesBtn   = document.getElementById('clear-files-btn');
const analyzeBtn      = document.getElementById('analyze-btn');
const downloadCsvBtn  = document.getElementById('download-csv-btn');
const viewReportBtn   = document.getElementById('view-report-btn');
const downloadRepBtn  = document.getElementById('download-report-btn');
const navReportBtn    = document.getElementById('nav-report-btn');
const progressCont    = document.getElementById('progress-container');
const progressLabel   = document.getElementById('progress-label');
const progressPct     = document.getElementById('progress-pct');
const progressFill    = document.getElementById('progress-fill');
const emptyState      = document.getElementById('empty-state');
const tableContainer  = document.getElementById('table-container');
const resultsTbody    = document.getElementById('results-tbody');
const resultCountLbl  = document.getElementById('result-count-label');
const toastContainer  = document.getElementById('toast-container');
const statProcessed   = document.getElementById('stat-processed');
const statAnomalies   = document.getElementById('stat-anomalies');
const statValid       = document.getElementById('stat-valid');
const filterBtns      = document.querySelectorAll('.filter-btn');

// ── state
let selectedFiles  = [];
let allResults     = [];
let activeFilter   = 'all';

// ═══════════════════════════ TOASTS ════════════════════════════
function showToast(msg, type = 'info', duration = 4000) {
  const icons = { success: '✓', error: '✕', info: 'ℹ' };
  const t = document.createElement('div');
  t.className = `toast ${type}`;
  t.innerHTML = `<span class="toast-icon">${icons[type]}</span><span>${msg}</span>`;
  toastContainer.appendChild(t);
  setTimeout(() => {
    t.style.animation = 'toastOut .3s ease forwards';
    setTimeout(() => t.remove(), 300);
  }, duration);
}

// ═══════════════════════════ PROGRESS ══════════════════════════
function setProgress(pct, label = '') {
  progressFill.style.width = `${pct}%`;
  progressPct.textContent  = `${Math.round(pct)}%`;
  if (label) progressLabel.textContent = label;
}

function showProgress(show) {
  progressCont.hidden = !show;
}

// ═══════════════════════════ FILE HANDLING ═════════════════════
function updateFileList() {
  const n = selectedFiles.length;
  if (n === 0) {
    fileList.hidden = true;
    analyzeBtn.disabled = true;
    return;
  }
  fileList.hidden     = false;
  analyzeBtn.disabled = false;
  fileCountLabel.textContent = `${n} file${n > 1 ? 's' : ''} selected`;

  fileChips.innerHTML = '';
  selectedFiles.forEach((file, i) => {
    const chip = document.createElement('div');
    chip.className = 'file-chip';
    const ext = file.name.split('.').pop().toUpperCase();
    chip.innerHTML = `
      <span class="chip-icon">${ext === 'PDF' ? '📄' : '🖼️'}</span>
      <span>${file.name}</span>
      <button class="chip-remove" data-idx="${i}" title="Remove">×</button>`;
    fileChips.appendChild(chip);
  });

  fileChips.querySelectorAll('.chip-remove').forEach(btn => {
    btn.addEventListener('click', () => {
      selectedFiles.splice(+btn.dataset.idx, 1);
      updateFileList();
    });
  });
}

function addFiles(incoming) {
  const allowed = ['image/png', 'image/jpeg', 'image/jpg'];
  let added = 0;
  Array.from(incoming).forEach(f => {
    if (!allowed.includes(f.type) && !['png','jpg','jpeg'].includes(f.name.split('.').pop().toLowerCase())) {
      showToast(`Skipped "${f.name}" – unsupported format`, 'error');
      return;
    }
    // prevent duplicates by name+size
    if (!selectedFiles.find(x => x.name === f.name && x.size === f.size)) {
      selectedFiles.push(f);
      added++;
    }
  });
  if (added) updateFileList();
}

// ── Drag & Drop
uploadZone.addEventListener('click', () => fileInput.click());
uploadZone.querySelector('.upload-browse').addEventListener('click', e => { e.stopPropagation(); fileInput.click(); });
fileInput.addEventListener('change', () => { addFiles(fileInput.files); fileInput.value = ''; });

uploadZone.addEventListener('dragenter', e => { e.preventDefault(); uploadZone.classList.add('drag-over'); });
uploadZone.addEventListener('dragleave', e => { if (!uploadZone.contains(e.relatedTarget)) uploadZone.classList.remove('drag-over'); });
uploadZone.addEventListener('dragover', e => e.preventDefault());
uploadZone.addEventListener('drop', e => {
  e.preventDefault();
  uploadZone.classList.remove('drag-over');
  addFiles(e.dataTransfer.files);
});

clearFilesBtn.addEventListener('click', () => {
  selectedFiles = [];
  updateFileList();
});

// ═══════════════════════════ ANALYZE ═══════════════════════════
analyzeBtn.addEventListener('click', async () => {
  if (selectedFiles.length === 0) return;

  analyzeBtn.disabled    = true;
  analyzeBtn.textContent = 'Processing…';
  showProgress(true);
  setProgress(5, 'Uploading files…');

  const form = new FormData();
  selectedFiles.forEach(f => form.append('invoices', f));

  try {
    // Animate progress while waiting (fake progress for UX)
    let fakePct = 5;
    const fakeTimer = setInterval(() => {
      fakePct = Math.min(fakePct + (90 - fakePct) * 0.07, 88);
      setProgress(fakePct, 'Running OCR & analysis…');
    }, 400);

    const res  = await fetch('/api/process', { method: 'POST', body: form });
    clearInterval(fakeTimer);

    if (!res.ok) throw new Error(`Server error ${res.status}`);

    const data = await res.json();
    setProgress(100, 'Done!');

    if (data.errors && data.errors.length > 0) {
      data.errors.forEach(err => showToast(err, 'error', 6000));
    }

    if (data.results && data.results.length > 0) {
      allResults = data.results;
      renderTable(allResults);
      updateHeroStats(allResults);
      enableActionButtons();
      showToast(`✓ Processed ${data.results.length} invoice${data.results.length>1?'s':''}`, 'success');
    } else if (!data.errors?.length) {
      showToast('No results returned. Check console.', 'error');
    }
  } catch (err) {
    showToast(`Error: ${err.message}`, 'error', 7000);
    console.error(err);
  } finally {
    setTimeout(() => {
      showProgress(false);
      setProgress(0);
      analyzeBtn.disabled    = false;
      analyzeBtn.innerHTML   = `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg> Analyze Invoices`;
    }, 1200);
  }
});

// ═══════════════════════════ TABLE RENDERING ═══════════════════
function badge(condition, trueText, falseText, trueClass='badge-ok', falseClass='badge-fail') {
  const cls  = condition ? trueClass : falseClass;
  const text = condition ? trueText  : falseText;
  return `<span class="badge-valid ${cls}">${text}</span>`;
}

function renderTable(data) {
  resultsTbody.innerHTML = '';
  emptyState.hidden     = true;
  tableContainer.hidden = false;

  const filtered = filterRows(data, activeFilter);
  resultCountLbl.textContent = `${filtered.length} invoice${filtered.length !== 1 ? 's' : ''}`;

  filtered.forEach((r, i) => {
    const isValid   = r.is_valid   === true  || r.is_valid   === 'True'  || r.is_valid   === 'true';
    const isAnomaly = r.is_anomaly === true  || r.is_anomaly === 'True'  || r.is_anomaly === 'true';
    const amtStr    = r.amount && r.amount !== '—' ? `₹ ${r.amount}` : '—';
    const vendorStr = (r.vendor || '—').slice(0, 26) + ((r.vendor || '').length > 26 ? '…' : '');

    const tr = document.createElement('tr');
    tr.style.animationDelay = `${i * 0.04}s`;
    tr.innerHTML = `
      <td class="row-idx">${i + 1}</td>
      <td><span class="filename clickable-file" title="${r.file_name}" data-filename="${r.file_name}" style="cursor: pointer; color: #00D4AA; text-decoration: underline;">${r.file_name}</span></td>
      <td>${r.invoice_number || '—'}</td>
      <td>${r.date || '—'}</td>
      <td title="${r.vendor || ''}">${vendorStr}</td>
      <td class="amount-val">${amtStr}</td>
      <td>${badge(isValid, '✓ Valid', '✕ Invalid')}</td>
      <td>${badge(!isAnomaly, '✓ Normal', '⚠ Anomaly', 'badge-ok', 'badge-warn')}</td>
      <td class="reason-txt">${r.anomaly_reason || '—'}</td>`;
    resultsTbody.appendChild(tr);
  });

  if (filtered.length === 0) {
    resultsTbody.innerHTML = `<tr><td colspan="9" style="text-align:center;color:var(--text-muted);padding:40px">No results match this filter.</td></tr>`;
  } else {
    resultsTbody.querySelectorAll('.clickable-file').forEach(el => {
      el.addEventListener('click', () => printStructure(el.dataset.filename));
    });
  }
}

function printStructure(filename) {
  fetch('/api/print-structure', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ filename })
  })
  .then(res => res.json())
  .then(data => {
    if (data.success) {
      showToast('Check terminal for DataFrame structure', 'success');
    } else {
      showToast('Error printing structure', 'error');
    }
  })
  .catch(err => {
    console.error(err);
    showToast('Error printing structure', 'error');
  });
}

function filterRows(data, filter) {
  if (filter === 'anomaly') return data.filter(r => r.is_anomaly === true || r.is_anomaly === 'True' || r.is_anomaly === 'true');
  if (filter === 'invalid') return data.filter(r => !(r.is_valid === true || r.is_valid === 'True' || r.is_valid === 'true'));
  return data;
}

// ── Filter buttons
filterBtns.forEach(btn => {
  btn.addEventListener('click', () => {
    filterBtns.forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    activeFilter = btn.dataset.filter;
    if (allResults.length > 0) renderTable(allResults);
  });
});

// ═══════════════════════════ HERO STATS ════════════════════════
function updateHeroStats(results) {
  const anomalies = results.filter(r => r.is_anomaly === true || r.is_anomaly === 'True' || r.is_anomaly === 'true').length;
  const valid     = results.filter(r => r.is_valid   === true || r.is_valid   === 'True' || r.is_valid   === 'true').length;
  animateNum(statProcessed, results.length);
  animateNum(statAnomalies, anomalies);
  animateNum(statValid,     valid);
}

function animateNum(el, target) {
  let start = 0;
  const step = Math.ceil(target / 20);
  const timer = setInterval(() => {
    start = Math.min(start + step, target);
    el.textContent = start;
    if (start >= target) clearInterval(timer);
  }, 35);
}

// ═══════════════════════════ ENABLE ACTIONS ════════════════════
function enableActionButtons() {
  downloadCsvBtn.disabled = false;
  viewReportBtn.disabled  = false;
  downloadRepBtn.disabled = false;
}

// ═══════════════════════════ DOWNLOADS ════════════════════════
downloadCsvBtn.addEventListener('click', () => {
  const a = document.createElement('a');
  a.href = '/api/download-csv';
  a.download = 'invoice_results.csv';
  a.click();
  showToast('Downloading CSV…', 'success');
});

viewReportBtn.addEventListener('click', () => {
  showToast('Generating report…', 'info');
  window.open('/api/report', '_blank');
});

downloadRepBtn.addEventListener('click', () => {
  window.open('/api/report?download_pdf=true', '_blank');
  showToast('Generating PDF report…', 'success');
});

navReportBtn.addEventListener('click', () => {
  if (allResults.length > 0) {
    showToast('Generating report…', 'info');
    window.open('/api/report', '_blank');
  } else {
    showToast('Process invoices first to generate a report.', 'error');
  }
});
