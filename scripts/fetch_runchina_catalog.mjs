// 从中国马拉松官网（runchina.org.cn）的公开接口拉取赛历数据
// API: POST https://api-changzheng.chinaath.com/changzheng-content-center-api/api/homePage/official/searchCompetitionMls
// 输出: data/raw/runchina_competitions.json（原始）+ data/events_runChina_2026.csv（筛 2026）
import { writeFileSync, mkdirSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const API = 'https://api-changzheng.chinaath.com/changzheng-content-center-api/api/homePage/official/searchCompetitionMls';
const HEADERS = {
  'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131 Safari/537.36',
  'Content-Type': 'application/json', 'Origin': 'https://www.runchina.org.cn', 'Referer': 'https://www.runchina.org.cn/',
};
const sleep = (ms) => new Promise(r => setTimeout(r, ms));

async function getPage(page) {
  let lastErr;
  for (let attempt = 1; attempt <= 5; attempt++) {
    try {
      const r = await fetch(API, { method: 'POST', headers: HEADERS, body: JSON.stringify({ pageNo: page, pageSize: 100 }) });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return await r.json();
    } catch (e) { lastErr = e; console.log('retry page', page, 'attempt', attempt, String(e.message).slice(0, 60)); await sleep(1500 * attempt); }
  }
  throw lastErr;
}

const dir = resolve(ROOT, 'data', 'raw'); mkdirSync(dir, { recursive: true });
const all = [];
let page = 1, pageCount = 1;
while (page <= pageCount && page <= 80) {
  const j = await getPage(page);
  const d = j.data || {};
  if (page === 1) { pageCount = d.pageCount; console.log('totalCount', d.totalCount, 'pageCount', pageCount, 'pageSize', d.pageSize); }
  const rows = d.results || [];
  all.push(...rows);
  if (rows.length) writeFileSync(resolve(dir, 'runchina_competitions.partial.json'), JSON.stringify(all), 'utf8');
  console.log('page', page, 'rows', rows.length, 'cum', all.length);
  if (!rows.length) break;
  page++;
  await sleep(300);
}
writeFileSync(resolve(dir, 'runchina_competitions.json'), JSON.stringify(all), 'utf8');
console.log('saved raw', all.length);

const years = {};
for (const x of all) { const y = String(x.raceTime || '').slice(0, 4); years[y] = (years[y] || 0) + 1; }
console.log('years', JSON.stringify(years));
const y2026 = all.filter(x => String(x.raceTime || '').startsWith('2026'));
console.log('2026 count', y2026.length);

const esc = (s) => { s = String(s ?? ''); return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
const header = ['raceId', 'raceName', 'raceGrade', 'raceTime', 'raceAddress', 'raceItem', 'raceScale'];
const csv = [header.join(',')].concat(y2026.map(x => header.map(h => esc(Array.isArray(x[h]) ? JSON.stringify(x[h]) : x[h])).join(','))).join('\n');
writeFileSync(resolve(ROOT, 'data', 'events_runChina_2026.csv'), '\uFEFF' + csv, 'utf8');
console.log('wrote', y2026.length, 'rows -> data/events_runChina_2026.csv');
