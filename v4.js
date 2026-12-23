/* V4 issuer selector: conservative, provenance-gated financial coverage. */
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
    let observations = [];
    try {
      const source = await fetch('data/v4_verified_observations.json', {cache: 'no-store'});
      if (source.ok) {
        const loaded = await source.json();
        if (!Array.isArray(loaded)) throw new Error('Invalid observation format');
        observations = loaded;
      }
    } catch (error) { console.warn('V4 verified observation feed unavailable:', error.message); }
    const counts = new Map();
    const accepted = new Map();
    const conflicted = new Set();
    const ids = new Set(issuers.map(x => x.id));
    for (const fact of observations) {
      if (!fact || typeof fact !== 'object' || fact.verification_status !== 'verified' || !ids.has(fact.company)) continue;
      if (!/^20(?:0[6-9]|1[0-9]|2[0-5])A$/.test(fact.period || '')) continue;
      if (!['metric', 'reviewer', 'reviewed_at', 'source_document', 'source_url'].every(k => typeof fact[k] === 'string' && fact[k].trim())) continue;
      if (!Number.isInteger(fact.source_page) || fact.source_page < 1) continue;
      const key = JSON.stringify([fact.company, fact.period, fact.metric]);
      if (conflicted.has(key)) continue;
      // Byte-equivalent duplicates are one observation; different versions
      // of the same metric/year are withheld pending reconciliation.
      const fingerprint = JSON.stringify(fact);
      if (accepted.has(key)) {
        if (accepted.get(key).fingerprint !== fingerprint) { accepted.delete(key); conflicted.add(key); }
        continue;
      }
      accepted.set(key, {fact, fingerprint});
    }
    for (const {fact} of accepted.values()) {
      const key = fact.company + ':' + fact.period.slice(0, 4);
      counts.set(key, (counts.get(key) || 0) + 1);
    }
    const all = document.createElement('option'); all.value = ''; all.textContent = 'All 10 companies'; company.appendChild(all);
    issuers.forEach(x => { const opt = document.createElement('option'); opt.value = x.id; opt.textContent = x.name + ' (' + x.ticker + ')'; company.appendChild(opt); });
    const allYears = document.createElement('option'); allYears.value = ''; allYears.textContent = 'All years'; year.appendChild(allYears);
    for (let y = 2025; y >= 2006; y--) { const opt = document.createElement('option'); opt.value = String(y); opt.textContent = String(y); year.appendChild(opt); }
    function render() {
      rows.replaceChildren();
      const selected = issuers.filter(x => !company.value || x.id === company.value);
      const years = year.value ? [Number(year.value)] : Array.from({length: 20}, (_, i) => 2006 + i);
      const fragment = document.createDocumentFragment();
      let covered = 0;
      for (const issuer of selected) for (const y of years) {
        const count = counts.get(issuer.id + ':' + y) || 0;
        if (count) covered++;
        const tr = document.createElement('tr');
        for (const value of [issuer.name, issuer.ticker + (issuer.market === 'SSE' ? '.SH' : '.SZ'), String(y), count ? String(count) + ' verified observation(s)' : 'Unavailable', 'Not established']) {
          const td = document.createElement('td'); td.textContent = value; tr.appendChild(td);
        }
        fragment.appendChild(tr);
      }
      rows.appendChild(fragment);
      summary.textContent = selected.length + ' issuer(s), ' + (selected.length * years.length) + ' issuer-year slots; ' + covered + ' with at least one provenance-gated observation. Full financial statement verification is not established.';
    }
    company.addEventListener('change', render); year.addEventListener('change', render); render();
  } catch (error) { summary.textContent = 'Unable to load V4 company coverage: ' + error.message; }
})();
