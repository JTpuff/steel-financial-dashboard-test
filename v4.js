/* V4 issuer selector and honest data coverage; no inferred financial facts. */
(async function () {
  const company = document.getElementById('v4-company');
  const year = document.getElementById('v4-year');
  const rows = document.getElementById('v4-rows');
  const summary = document.getElementById('v4-summary');
  try {
    const response = await fetch('config/v4_target_companies.json', {cache: 'no-store'});
    if (!response.ok) throw new Error('Issuer configuration HTTP ' + response.status);
    const issuers = await response.json();
    if (!Array.isArray(issuers) || issuers.length !== 10 || new Set(issuers.map(x => x.id)).size !== 10) throw new Error('Expected ten unique issuers');
    const all = document.createElement('option'); all.value = ''; all.textContent = 'All 10 companies'; company.appendChild(all);
    issuers.forEach(x => { const opt = document.createElement('option'); opt.value = x.id; opt.textContent = x.name + ' (' + x.ticker + ')'; company.appendChild(opt); });
    const allYears = document.createElement('option'); allYears.value = ''; allYears.textContent = 'All years'; year.appendChild(allYears);
    for (let y = 2025; y >= 2006; y--) { const opt = document.createElement('option'); opt.value = String(y); opt.textContent = String(y); year.appendChild(opt); }
    function render() {
      rows.replaceChildren();
      const selected = issuers.filter(x => !company.value || x.id === company.value);
      const years = year.value ? [Number(year.value)] : Array.from({length: 20}, (_, i) => 2006 + i);
      const fragment = document.createDocumentFragment();
      for (const issuer of selected) for (const y of years) {
        const tr = document.createElement('tr');
        for (const value of [issuer.name, issuer.ticker + (issuer.market === 'SSE' ? '.SH' : '.SZ'), String(y), 'Unavailable', 'Not verified']) {
          const td = document.createElement('td'); td.textContent = value; tr.appendChild(td);
        }
        fragment.appendChild(tr);
      }
      rows.appendChild(fragment);
      summary.textContent = selected.length + ' issuer(s), ' + (selected.length * years.length) + ' issuer-year slots. Verified financial observations are not connected to this view yet.';
    }
    company.addEventListener('change', render); year.addEventListener('change', render); render();
  } catch (error) { summary.textContent = 'Unable to load V4 company coverage: ' + error.message; }
})();
