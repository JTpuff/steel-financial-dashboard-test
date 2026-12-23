/* Read-only metric comparison; only individually reviewed observations are shown. */
(async function () {
  const mount = document.getElementById('v4-metrics');
  const selector = document.getElementById('v4-metric-select');
  const companyFilter = document.getElementById('v4-company');
  const yearFilter = document.getElementById('v4-year');
  if (!mount || !selector) return;
  const metrics = ['revenue', 'net_income', 'operating_cash_flow', 'total_assets', 'total_liabilities'];
  const accepted = new Map();
  const conflicted = new Set();
  for (const name of metrics) { const option = document.createElement('option'); option.value = name; option.textContent = name.replaceAll('_', ' '); selector.appendChild(option); }
  try {
    const [companyResponse, factResponse] = await Promise.all([fetch('config/v4_target_companies.json'), fetch('data/v4_verified_observations.json')]);
    if (!companyResponse.ok || !factResponse.ok) throw new Error('Data source unavailable');
    const companies = await companyResponse.json();
    const facts = await factResponse.json();
    if (!Array.isArray(companies) || companies.length !== 10 || !Array.isArray(facts)) throw new Error('Invalid source format');
    const byId = new Map(companies.map(c => [c.id, c]));
    for (const row of facts) {
      if (!row || row.verification_status !== 'verified' || !byId.has(row.company) || !metrics.includes(row.metric)) continue;
      if (!/^20(?:0[6-9]|1[0-9]|2[0-5])A$/.test(row.period || '')) continue;
      if (!row.reviewer || !row.reviewed_at || !row.source_document || !row.source_url || !Number.isInteger(row.source_page) || row.source_page < 1) continue;
      if (typeof row.value !== 'number' || !Number.isFinite(row.value) || typeof row.unit !== 'string' || !row.unit.trim()) continue;
      const key = JSON.stringify([row.company, row.period, row.metric]);
      // Any duplicate key is quarantined permanently, regardless of later rows.
      if (conflicted.has(key)) continue;
      if (accepted.has(key)) { accepted.delete(key); conflicted.add(key); continue; }
      accepted.set(key, row);
    }
    function render() {
      mount.replaceChildren();
      const metric = selector.value;
      const selectedCompany = companyFilter ? companyFilter.value : '';
      const selectedYear = yearFilter ? yearFilter.value : '';
      const items = [...accepted.values()].filter(row => row.metric === metric && (!selectedCompany || row.company === selectedCompany) && (!selectedYear || row.period === selectedYear + 'A')).sort((a,b) => a.period.localeCompare(b.period) || a.company.localeCompare(b.company));
      if (!items.length) { mount.textContent = 'No verified ' + metric.replaceAll('_', ' ') + ' observations available for the selected filters. No values have been estimated.'; return; }
      const table = document.createElement('table'); table.className = 'v4-table';
      const head = document.createElement('thead'); const hr = document.createElement('tr');
      for (const label of ['Company', 'Year', 'Value', 'Unit', 'Source']) { const th = document.createElement('th'); th.textContent = label; hr.appendChild(th); }
      head.appendChild(hr); table.appendChild(head);
      const body = document.createElement('tbody');
      for (const row of items) {
        const tr = document.createElement('tr');
        for (const text of [byId.get(row.company).name, row.period.slice(0,4), String(row.value), row.unit]) { const td = document.createElement('td'); td.textContent = text; tr.appendChild(td); }
        const td = document.createElement('td'); const a = document.createElement('a');
        try { const url = new URL(row.source_url, window.location.href); if (url.protocol === 'https:' || url.protocol === 'http:') { a.href = url.href; a.textContent = 'Report p.' + row.source_page; a.rel = 'noopener noreferrer'; a.target = '_blank'; td.appendChild(a); } else td.textContent = 'Invalid source URL'; }
        catch (_) { td.textContent = 'Invalid source URL'; }
        tr.appendChild(td); body.appendChild(tr);
      }
      table.appendChild(body); mount.appendChild(table);
    }
    selector.addEventListener('change', render);
    if (companyFilter) companyFilter.addEventListener('change', render);
    if (yearFilter) yearFilter.addEventListener('change', render);
    render();
  } catch (error) { mount.textContent = 'Metric comparison unavailable: ' + error.message; }
})();
