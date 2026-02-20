const API_BASE = '/api';

export async function testConnection() {
  const res = await fetch(`${API_BASE}/connection/test`, { method: 'POST' });
  return res.json();
}

export async function getDatabases() {
  const res = await fetch(`${API_BASE}/databases`);
  return res.json();
}

export async function getSchemas(database) {
  const res = await fetch(`${API_BASE}/schemas/${database}`);
  return res.json();
}

export async function getTables(database, schema) {
  const res = await fetch(`${API_BASE}/tables/${database}/${schema}`);
  return res.json();
}

export async function getSemanticViews(database, schema) {
  const res = await fetch(`${API_BASE}/semantic-views/${database}/${schema}`);
  return res.json();
}

export async function profileTable(database, schema, table, sampleSize = 10000) {
  const res = await fetch(`${API_BASE}/profile`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ database, schema, table, sample_size: sampleSize })
  });
  return res.json();
}

export async function suggestTarget(database, schema, table, goal) {
  const res = await fetch(`${API_BASE}/suggest-target`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ database, schema, table, goal })
  });
  return res.json();
}

export async function selectFeatures(params) {
  const res = await fetch(`${API_BASE}/select-features`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params)
  });
  return res.json();
}

export async function analyzeTable(params) {
  const res = await fetch(`${API_BASE}/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params)
  });
  return res.json();
}
