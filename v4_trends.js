/* Historical trend: no interpolation, no cross-unit aggregation, no unreviewed values. */
(async function () {
  const mount = document.getElementById('v4-trends');
  const company = document.getElementById('v4-company');
  const metric = document.getElementById('v4-metric-select');
  if (!mount || !company || !metric) return;
  try {
    const response = await fetch('data/v4_verified_observations.json', {cache:'no-store'});
    if (!response.ok) throw new Error('Verified data unavailable');
    const facts = await response.json();
    if (!Array.isArray(facts)) throw new Error('Invalid observation format');
    const accepted = new Map(), conflicts = new Set();
    for (const row of facts) {
      if (!row || row.verification_status !== 'verified' || !/^20(?:0[6-9]|1[0-9]|2[0-5])A$/.test(row.period || '')) continue;
      if (!row.company || !row.metric || !row.reviewer || !row.reviewed_at || !row.source_document || !/^https?:\/\//.test(row.source_url || '') || !Number.isInteger(row.source_page) || row.source_page < 1) continue;
      if (typeof row.value !== 'number' || !Number.isFinite(row.value) || typeof row.unit !== 'string' || !row.unit.trim()) continue;
      const key = JSON.stringify([row.company,row.period,row.metric]);
      if (conflicts.has(key)) continue;
      if (accepted.has(key)) { accepted.delete(key); conflicts.add(key); continue; }
      accepted.set(key,row);
    }
    function render() {
      mount.replaceChildren();
      if (!company.value) { mount.textContent = 'Select one company to view a historical trend. No cross-company values are aggregated.'; return; }
      const rows = [...accepted.values()].filter(r => r.company === company.value && r.metric === metric.value).sort((a,b)=>a.period.localeCompare(b.period));
      if (!rows.length) { mount.textContent = 'No verified annual trend observations available. Missing years are not estimated.'; return; }
      const units = new Set(rows.map(r => r.unit.trim()));
      if (units.size !== 1) { mount.textContent = 'Trend unavailable: observations use different units. No automatic conversion was applied.'; return; }
      const title = document.createElement('p'); title.textContent = metric.value.replaceAll('_',' ') + ' (' + rows[0].unit + '), verified years only'; mount.appendChild(title);
      const max = Math.max(...rows.map(r=>Math.abs(r.value)),1);
      const plot = document.createElement('div'); plot.className = 'v4-trend-bars'; plot.setAttribute('role','list');
      for (const row of rows) {
        const item = document.createElement('div'); item.className='v4-trend-item'; item.setAttribute('role','listitem');
        const label = document.createElement('span'); label.textContent=row.period.slice(0,4); item.appendChild(label);
        const bar = document.createElement('div'); bar.className='v4-trend-track';
        const fill = document.createElement('div'); fill.className='v4-trend-fill'; fill.style.width=(Math.abs(row.value)/max*100).toFixed(2)+'%';
        if (row.value < 0) fill.className += ' negative';
        bar.appendChild(fill); item.appendChild(bar);
        const value = document.createElement('span'); value.textContent=String(row.value)+(row.value<0?' (negative)':''); item.appendChild(value);
        plot.appendChild(item);
      }
      mount.appendChild(plot);
      const note=document.createElement('p');note.textContent='Bars show absolute magnitude; negative values are marked separately. Gaps indicate missing or quarantined years.';mount.appendChild(note);
    }
    company.addEventListener('change',render); metric.addEventListener('change',render); render();
  } catch (error) { mount.textContent = 'Historical trend unavailable: ' + error.message; }
})();
