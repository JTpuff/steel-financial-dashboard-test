import assert from 'node:assert/strict';
import fs from 'node:fs';
const candidates=JSON.parse(fs.readFileSync('data/v4_candidate_observations.json','utf8'));
const verified=JSON.parse(fs.readFileSync('data/v4_verified_observations.json','utf8'));
assert.ok(Array.isArray(candidates) && candidates.length>=2);
assert.ok(Array.isArray(verified));
const expected={'2024A':322115845919.76,'2023A':344500428314.62};
for (const row of candidates) {
  assert.equal(row.company,'baosteel');
  assert.equal(row.metric,'revenue');
  assert.equal(row.value,expected[row.period]);
  assert.equal(row.unit,'CNY');
  assert.equal(row.verification_status,'candidate');
  assert.equal(row.source_url,'https://<scrubbed-url-domain>/finalpage/2025-04-26/1223329102.PDF');
  assert.equal(row.source_page,null);
  assert.equal(row.reviewer,null);
  assert.equal(row.reviewed_at,null);
  assert.ok(!verified.some(v=>v.company===row.company&&v.period===row.period&&v.metric===row.metric),'Unreviewed candidate must not be promoted');
}
console.log('Real annual report candidates staged without premature verification');
