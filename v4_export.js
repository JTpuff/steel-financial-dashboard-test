/* Export only visible V4 coverage rows. This never changes financial data. */
(function () {
  const button = document.getElementById('v4-export');
  const table = document.getElementById('v4-coverage-table');
  const status = document.getElementById('v4-export-status');
  if (!button || !table || !status) return;
  const escape = value => {
    let text = String(value ?? '');
    // Prevent spreadsheet formula execution when opening downloaded CSV.
    if (/^[\s]*[=+@-]/.test(text)) text = "'" + text;
    return '"' + text.replace(/"/g, '""') + '"';
  };
  button.disabled = false;
  button.addEventListener('click', () => {
    const headers = Array.from(table.querySelectorAll('thead th'), cell => cell.textContent.trim());
    const rows = Array.from(table.querySelectorAll('tbody tr'), tr => Array.from(tr.querySelectorAll('td'), td => td.textContent.trim()));
    if (!rows.length) { status.textContent = 'No coverage rows to export.'; return; }
    const csv = '\ufeff' + [headers, ...rows].map(row => row.map(escape).join(',')).join('\r\n') + '\r\n';
    const url = URL.createObjectURL(new Blob([csv], {type: 'text/csv;charset=utf-8'}));
    const link = document.createElement('a');
    link.href = url;
    link.download = 'steel-v4-coverage-filtered.csv';
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    status.textContent = rows.length + ' displayed issuer-year rows exported. Unavailable data remains unavailable.';
  });
})();
