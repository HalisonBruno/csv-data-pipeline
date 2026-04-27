"""
app.py  –  CSV Data Pipeline  |  Web Interface
Run:  python app.py
Then open:  http://localhost:5002
"""

import csv
import io
import json
import os
import tempfile
from flask import Flask, render_template_string, request, jsonify
from pipeline import CSVPipeline

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>CSV Data Pipeline</title>
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500&family=Manrope:wght@400;600;800&display=swap" rel="stylesheet">
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

  :root {
    --bg:      #0f1117;
    --bg2:     #161b27;
    --bg3:     #1e2433;
    --border:  #252d40;
    --accent:  #6366f1;
    --accent2: #818cf8;
    --green:   #34d399;
    --red:     #f87171;
    --orange:  #fb923c;
    --muted:   #64748b;
    --text:    #e2e8f0;
    --mono:    'JetBrains Mono', monospace;
    --sans:    'Manrope', sans-serif;
    --r:       10px;
  }

  body {
    background: var(--bg);
    color: var(--text);
    font-family: var(--sans);
    min-height: 100vh;
    display: flex;
    flex-direction: column;
  }

  /* ── Header ── */
  header {
    padding: 16px 40px;
    border-bottom: 1px solid var(--border);
    display: flex;
    align-items: center;
    gap: 14px;
    background: var(--bg2);
  }
  .logo {
    width: 36px; height: 36px;
    background: var(--accent);
    border-radius: 8px;
    display: grid; place-items: center;
    font-size: 18px;
    flex-shrink: 0;
  }
  header h1 { font-size: 17px; font-weight: 800; color: var(--text); }
  header p  { font-size: 12px; color: var(--muted); font-family: var(--mono); margin-top: 2px; }
  .ver {
    margin-left: auto;
    background: var(--bg3);
    border: 1px solid var(--border);
    color: var(--accent2);
    font-family: var(--mono);
    font-size: 11px;
    padding: 4px 10px;
    border-radius: 20px;
  }

  /* ── Pipeline steps header ── */
  .steps {
    display: flex;
    gap: 0;
    padding: 0 40px;
    background: var(--bg2);
    border-bottom: 1px solid var(--border);
    overflow-x: auto;
  }
  .step {
    padding: 12px 24px;
    font-size: 11px;
    font-family: var(--mono);
    color: var(--muted);
    border-bottom: 2px solid transparent;
    white-space: nowrap;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .step.done   { color: var(--green);  border-color: var(--green); }
  .step.active { color: var(--accent2); border-color: var(--accent2); }
  .step-num {
    width: 20px; height: 20px;
    border-radius: 50%;
    background: var(--bg3);
    border: 1px solid var(--border);
    display: grid; place-items: center;
    font-size: 10px;
  }
  .step.done .step-num   { background: var(--green);  border-color: var(--green);  color: #0f1117; }
  .step.active .step-num { background: var(--accent);  border-color: var(--accent); color: #fff; }

  /* ── Main layout ── */
  main {
    display: grid;
    grid-template-columns: 320px 1fr;
    gap: 0;
    flex: 1;
  }

  /* ── Sidebar ── */
  aside {
    border-right: 1px solid var(--border);
    background: var(--bg2);
    padding: 24px;
    display: flex;
    flex-direction: column;
    gap: 20px;
  }

  .section-label {
    font-size: 10px;
    font-family: var(--mono);
    color: var(--muted);
    text-transform: uppercase;
    letter-spacing: .1em;
    margin-bottom: 8px;
  }

  /* dropzone */
  .dropzone {
    border: 2px dashed var(--border);
    border-radius: var(--r);
    padding: 28px 16px;
    text-align: center;
    cursor: pointer;
    transition: border-color .2s, background .2s;
    position: relative;
  }
  .dropzone:hover, .dropzone.drag { border-color: var(--accent); background: rgba(99,102,241,.05); }
  .dropzone input { position: absolute; inset: 0; opacity: 0; cursor: pointer; width: 100%; height: 100%; }
  .dropzone-icon { font-size: 28px; margin-bottom: 8px; }
  .dropzone h3 { font-size: 13px; font-weight: 800; margin-bottom: 4px; }
  .dropzone p  { font-size: 11px; color: var(--muted); font-family: var(--mono); }
  .file-tag {
    display: none;
    margin-top: 10px;
    background: var(--bg3);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 8px 12px;
    font-size: 11px;
    font-family: var(--mono);
    color: var(--accent2);
    word-break: break-all;
  }

  /* filters */
  .field { display: flex; flex-direction: column; gap: 5px; }
  .field label { font-size: 10px; font-family: var(--mono); color: var(--muted); text-transform: uppercase; letter-spacing: .08em; }
  input[type=text], select {
    background: var(--bg3);
    border: 1px solid var(--border);
    color: var(--text);
    border-radius: 6px;
    padding: 9px 11px;
    font-size: 12px;
    font-family: var(--mono);
    outline: none;
    transition: border-color .2s;
    width: 100%;
    appearance: none;
  }
  input:focus, select:focus { border-color: var(--accent); }

  /* toggles */
  .toggle-field { display: flex; align-items: center; justify-content: space-between; }
  .toggle-field label { font-size: 12px; color: var(--text); }
  .toggle {
    position: relative; width: 36px; height: 20px;
    background: var(--bg3); border: 1px solid var(--border);
    border-radius: 10px; cursor: pointer; transition: background .2s;
  }
  .toggle input { opacity: 0; position: absolute; }
  .toggle-knob {
    position: absolute; top: 2px; left: 2px;
    width: 14px; height: 14px; border-radius: 50%;
    background: var(--muted); transition: transform .2s, background .2s;
  }
  .toggle input:checked ~ .toggle-knob { transform: translateX(16px); background: var(--accent); }
  .toggle:has(input:checked) { background: rgba(99,102,241,.2); border-color: var(--accent); }

  /* run button */
  .btn-run {
    padding: 13px;
    background: var(--accent);
    color: #fff;
    font-family: var(--sans);
    font-weight: 800;
    font-size: 14px;
    border: none;
    border-radius: var(--r);
    cursor: pointer;
    transition: opacity .2s, transform .1s;
    width: 100%;
    display: flex; align-items: center; justify-content: center; gap: 8px;
  }
  .btn-run:hover { opacity: .9; }
  .btn-run:active { transform: scale(.98); }
  .btn-run:disabled { opacity: .4; cursor: not-allowed; }

  /* stats */
  .stats-grid {
    display: grid; grid-template-columns: 1fr 1fr; gap: 1px;
    background: var(--border); border-radius: 8px; overflow: hidden;
  }
  .stat {
    background: var(--bg3); padding: 12px 10px; text-align: center;
  }
  .sv { font-size: 22px; font-weight: 800; }
  .sl { font-size: 9px; font-family: var(--mono); color: var(--muted); text-transform: uppercase; margin-top: 2px; }
  .sv-kept    { color: var(--green); }
  .sv-dropped { color: var(--red); }
  .sv-total   { color: var(--accent2); }
  .sv-dup     { color: var(--orange); }

  /* ── Results pane ── */
  section {
    display: flex; flex-direction: column; overflow: hidden;
  }
  .results-bar {
    padding: 12px 24px;
    border-bottom: 1px solid var(--border);
    display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
    background: var(--bg2);
  }
  .rbl { font-size: 10px; font-family: var(--mono); color: var(--muted); text-transform: uppercase; letter-spacing: .1em; }
  .filter-tabs { display: flex; gap: 4px; }
  .tab {
    padding: 4px 10px; border-radius: 4px; font-size: 11px;
    font-family: var(--mono); border: 1px solid var(--border);
    background: var(--bg3); color: var(--muted); cursor: pointer; transition: all .15s;
  }
  .tab.on { background: var(--accent); color: #fff; border-color: var(--accent); }
  .export-row { margin-left: auto; display: flex; gap: 6px; }
  .btn-exp {
    padding: 5px 12px; border-radius: 5px; font-size: 11px; font-family: var(--mono);
    border: 1px solid var(--border); background: var(--bg3); color: var(--text);
    cursor: pointer; transition: border-color .2s, color .2s;
  }
  .btn-exp:hover { border-color: var(--accent2); color: var(--accent2); }

  /* table */
  .table-wrap { overflow: auto; flex: 1; }
  table { width: 100%; border-collapse: collapse; font-family: var(--mono); font-size: 11px; }
  thead th {
    padding: 9px 16px; text-align: left; font-size: 9px; color: var(--muted);
    text-transform: uppercase; letter-spacing: .1em; background: var(--bg2);
    border-bottom: 1px solid var(--border); white-space: nowrap; position: sticky; top: 0;
  }
  tbody tr { border-bottom: 1px solid var(--border); transition: background .1s; }
  tbody tr:hover { background: var(--bg2); }
  tbody td { padding: 9px 16px; vertical-align: middle; }
  .chip {
    display: inline-block; padding: 2px 7px; border-radius: 3px;
    font-size: 9px; font-weight: 600; text-transform: uppercase; letter-spacing: .05em;
  }
  .chip-kept    { background: rgba(52,211,153,.12); color: var(--green); }
  .chip-dropped { background: rgba(248,113,113,.12); color: var(--red); }
  .td-name { color: var(--text); font-weight: 500; }
  .td-addr { color: var(--muted); }
  .td-reason { color: var(--red); font-size: 10px; }

  /* empty / loading */
  .empty {
    flex: 1; display: flex; flex-direction: column;
    align-items: center; justify-content: center;
    gap: 10px; padding: 60px 20px; color: var(--muted);
    font-family: var(--mono); font-size: 12px;
  }
  .empty-icon { font-size: 38px; opacity: .4; }
  .spinner {
    width: 26px; height: 26px; border: 2px solid var(--border);
    border-top-color: var(--accent); border-radius: 50%;
    animation: spin .7s linear infinite;
  }
  @keyframes spin { to { transform: rotate(360deg); } }

  /* footer */
  footer {
    padding: 12px 40px; border-top: 1px solid var(--border);
    font-size: 11px; font-family: var(--mono); color: var(--muted);
    display: flex; gap: 16px; background: var(--bg2);
  }

  tbody tr { animation: rowIn .2s ease both; }
  @keyframes rowIn { from { opacity: 0; transform: translateY(3px); } }
</style>
</head>
<body>

<header>
  <div class="logo">⚙️</div>
  <div>
    <h1>CSV Data Pipeline</h1>
    <p>Filter · Format · Deduplicate · Export</p>
  </div>
  <span class="ver">v1.0.0</span>
</header>

<!-- Pipeline step indicators -->
<div class="steps">
  <div class="step" id="s1"><span class="step-num">1</span> Upload CSV</div>
  <div class="step" id="s2"><span class="step-num">2</span> Configure Filters</div>
  <div class="step" id="s3"><span class="step-num">3</span> Run Pipeline</div>
  <div class="step" id="s4"><span class="step-num">4</span> Export Results</div>
</div>

<main>
  <!-- Sidebar -->
  <aside>
    <div>
      <p class="section-label">01 — Input File</p>
      <div class="dropzone" id="dz">
        <input type="file" id="fileInput" accept=".csv">
        <div class="dropzone-icon">📊</div>
        <h3>Drop CSV here</h3>
        <p>or click to browse</p>
      </div>
      <div class="file-tag" id="fileTag"></div>
    </div>

    <div>
      <p class="section-label">02 — Filters</p>
      <div style="display:flex;flex-direction:column;gap:10px">
        <div class="field">
          <label>State filter (optional)</label>
          <input type="text" id="stateFilter" placeholder="e.g. CA" maxlength="2">
        </div>
        <div class="field">
          <label>Show in table</label>
          <select id="showSel">
            <option value="all">All records</option>
            <option value="kept">Kept only</option>
            <option value="dropped">Dropped only</option>
          </select>
        </div>
        <div class="toggle-field">
          <label>Require ZIP code</label>
          <label class="toggle"><input type="checkbox" id="reqZip"><span class="toggle-knob"></span></label>
        </div>
        <div class="toggle-field">
          <label>Require name</label>
          <label class="toggle"><input type="checkbox" id="reqName"><span class="toggle-knob"></span></label>
        </div>
        <div class="toggle-field">
          <label>Remove duplicates</label>
          <label class="toggle"><input type="checkbox" id="dedup" checked><span class="toggle-knob"></span></label>
        </div>
      </div>
    </div>

    <button class="btn-run" id="runBtn" onclick="runPipeline()" disabled>
      ▶ Run Pipeline
    </button>

    <div class="stats-grid" id="statsGrid" style="display:none">
      <div class="stat"><div class="sv sv-total"  id="svTotal">0</div><div class="sl">Total</div></div>
      <div class="stat"><div class="sv sv-kept"   id="svKept">0</div><div class="sl">Kept</div></div>
      <div class="stat"><div class="sv sv-dropped"id="svDrop">0</div><div class="sl">Dropped</div></div>
      <div class="stat"><div class="sv sv-dup"    id="svDup">0</div><div class="sl">Dupes</div></div>
    </div>
  </aside>

  <!-- Results -->
  <section>
    <div class="results-bar">
      <span class="rbl">03 — Results</span>
      <div class="filter-tabs" id="filterTabs" style="display:none">
        <button class="tab on"  id="tabAll"     onclick="setTab('all')">All</button>
        <button class="tab"     id="tabKept"    onclick="setTab('kept')">Kept</button>
        <button class="tab"     id="tabDropped" onclick="setTab('dropped')">Dropped</button>
      </div>
      <div class="export-row" id="exportRow" style="display:none">
        <button class="btn-exp" onclick="exportCSV()">⬇ CSV</button>
        <button class="btn-exp" onclick="exportJSON()">⬇ JSON</button>
      </div>
    </div>

    <div class="empty" id="emptyState">
      <div class="empty-icon">📋</div>
      <span>Upload a CSV and run the pipeline</span>
    </div>
    <div class="empty" id="loadingState" style="display:none">
      <div class="spinner"></div>
      <span>Processing…</span>
    </div>
    <div class="table-wrap" id="tableWrap" style="display:none">
      <table>
        <thead>
          <tr>
            <th>Status</th>
            <th>Name</th>
            <th>Street</th>
            <th>City</th>
            <th>State</th>
            <th>ZIP</th>
            <th>Email</th>
            <th>Drop Reason</th>
          </tr>
        </thead>
        <tbody id="tbody"></tbody>
      </table>
    </div>
  </section>
</main>

<footer>
  <span>csv-pipeline</span>
  <span>·</span>
  <span id="footerTxt">Ready</span>
</footer>

<script>
  let allRecords = [];
  let csvContent = '';
  let currentTab = 'all';

  // ── File handling ────────────────────────────────────────────────────────
  const dz = document.getElementById('dz');
  const fi = document.getElementById('fileInput');

  dz.addEventListener('dragover', e => { e.preventDefault(); dz.classList.add('drag'); });
  dz.addEventListener('dragleave', () => dz.classList.remove('drag'));
  dz.addEventListener('drop', e => {
    e.preventDefault(); dz.classList.remove('drag');
    const f = e.dataTransfer.files[0];
    if (f) loadFile(f);
  });
  fi.addEventListener('change', () => { if (fi.files[0]) loadFile(fi.files[0]); });

  function loadFile(file) {
    const reader = new FileReader();
    reader.onload = e => {
      csvContent = e.target.result;
      document.getElementById('fileTag').style.display = 'block';
      document.getElementById('fileTag').textContent = `📎 ${file.name} (${(file.size/1024).toFixed(1)} KB)`;
      document.getElementById('runBtn').disabled = false;
      setStep(2);
    };
    reader.readAsText(file);
  }

  // ── Run pipeline ─────────────────────────────────────────────────────────
  async function runPipeline() {
    if (!csvContent) return;
    setState('loading');
    setStep(3);

    const payload = {
      csv:          csvContent,
      state_filter: document.getElementById('stateFilter').value.trim().toUpperCase() || null,
      require_zip:  document.getElementById('reqZip').checked,
      require_name: document.getElementById('reqName').checked,
      deduplicate:  document.getElementById('dedup').checked,
    };

    try {
      const res  = await fetch('/run', { method: 'POST', headers: {'Content-Type':'application/json'}, body: JSON.stringify(payload) });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || 'Error');
      allRecords = data.records;
      renderTable(allRecords);
      document.getElementById('svTotal').textContent = data.total;
      document.getElementById('svKept').textContent  = data.kept;
      document.getElementById('svDrop').textContent  = data.dropped;
      document.getElementById('svDup').textContent   = data.duplicates;
      document.getElementById('statsGrid').style.display = 'grid';
      document.getElementById('filterTabs').style.display = '';
      document.getElementById('exportRow').style.display  = '';
      document.getElementById('footerTxt').textContent =
        `${data.total} records processed · ${data.kept} kept · ${data.dropped} dropped`;
      setState('results');
      setStep(4);
    } catch(err) {
      alert('Error: ' + err.message);
      setState('empty');
    }
  }

  // ── Table ────────────────────────────────────────────────────────────────
  function renderTable(records) {
    const show = currentTab;
    const filtered = show === 'all' ? records
      : records.filter(r => show === 'kept' ? r.kept : !r.kept);

    const tbody = document.getElementById('tbody');
    tbody.innerHTML = '';
    filtered.forEach((r, i) => {
      const tr = document.createElement('tr');
      tr.style.animationDelay = i * 12 + 'ms';
      const chipCls = r.kept ? 'chip-kept' : 'chip-dropped';
      const chipTxt = r.kept ? 'kept' : 'dropped';
      tr.innerHTML = `
        <td><span class="chip ${chipCls}">${chipTxt}</span></td>
        <td class="td-name">${esc(r['Full Name'] || '—')}</td>
        <td class="td-addr">${esc(r['Street'] || '—')}</td>
        <td class="td-addr">${esc(r['City']   || '—')}</td>
        <td class="td-addr">${esc(r['State']  || '—')}</td>
        <td class="td-addr">${esc(r['ZIP']    || '—')}</td>
        <td class="td-addr">${esc(r['Email']  || '—')}</td>
        <td class="td-reason">${esc(r['Drop Reason'] || '')}</td>`;
      tbody.appendChild(tr);
    });
  }

  function setTab(t) {
    currentTab = t;
    ['All','Kept','Dropped'].forEach(n =>
      document.getElementById('tab'+n).classList.toggle('on', n.toLowerCase() === t));
    renderTable(allRecords);
  }

  // ── Export ───────────────────────────────────────────────────────────────
  function exportCSV() {
    const kept = allRecords.filter(r => r.kept);
    if (!kept.length) return;
    const headers = ['Full Name','Street','City','State','ZIP','Mailing Address','Email','Phone','Processed At'];
    const rows = [headers.join(','), ...kept.map(r =>
      headers.map(h => `"${(r[h]||'').toString().replace(/"/g,'""')}"`).join(',')
    )];
    download(rows.join('\n'), 'mailing_list.csv', 'text/csv');
  }

  function exportJSON() {
    const kept = allRecords.filter(r => r.kept);
    download(JSON.stringify(kept, null, 2), 'mailing_list.json', 'application/json');
  }

  function download(content, name, type) {
    const a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([content], { type }));
    a.download = name; a.click();
  }

  // ── UI helpers ────────────────────────────────────────────────────────────
  function setState(s) {
    document.getElementById('emptyState').style.display   = s==='empty'   ? '' : 'none';
    document.getElementById('loadingState').style.display = s==='loading'  ? '' : 'none';
    document.getElementById('tableWrap').style.display    = s==='results'  ? '' : 'none';
  }

  function setStep(n) {
    for (let i = 1; i <= 4; i++) {
      const el = document.getElementById('s'+i);
      el.classList.toggle('done',   i < n);
      el.classList.toggle('active', i === n);
    }
  }

  function esc(s) {
    return (s||'').toString().replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');
  }

  setStep(1);
</script>
</body>
</html>"""


@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/run", methods=["POST"])
def run_route():
    data = request.get_json()

    pipeline = CSVPipeline(
        state_filter = data.get("state_filter"),
        require_zip  = data.get("require_zip",  False),
        require_name = data.get("require_name", False),
        deduplicate  = data.get("deduplicate",  True),
    )

    result = pipeline.run(data["csv"])

    # Count duplicates
    dup_count = sum(
        1 for r in result["records"]
        if r.drop_reason == "Duplicate"
    )

    records_out = []
    for r in result["records"]:
        d = r.to_full_dict()
        d["kept"]        = r.kept
        d["Drop Reason"] = r.drop_reason
        records_out.append(d)

    return jsonify({
        "records":    records_out,
        "total":      result["total"],
        "kept":       result["kept"],
        "dropped":    result["dropped"],
        "duplicates": dup_count,
    })


if __name__ == "__main__":
    print("\n" + "=" * 52)
    print("  CSV Data Pipeline  –  Web Interface")
    print("=" * 52)
    print("  Open in your browser:")
    print("  → http://localhost:5002")
    print("=" * 52 + "\n")
    app.run(debug=False, port=5002)
