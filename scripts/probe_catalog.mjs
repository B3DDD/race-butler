// 探测官方页面里的附件链接（xlsx/pdf/doc/附件）
const targets = process.argv.slice(2);
const UA = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36';
for (const url of targets) {
  try {
    const r = await fetch(url, { headers: { 'User-Agent': UA }, signal: AbortSignal.timeout(20000) });
    const html = await r.text();
    console.log('\n==', url, '->', r.status, html.length);
    const links = [...html.matchAll(/<a[^>]+href=["']([^"']+)["'][^>]*>(.*?)<\/a>/gis)]
      .map(m => [m[1], m[2].replace(/<[^>]+>/g, '').trim().slice(0, 30)])
      .filter(([h, t]) => /附件|\.xlsx|\.xls|\.pdf|\.doc|\.csv|附件下载/.test(h + ' ' + t));
    for (const [h, t] of links.slice(0, 20)) console.log('LINK', t, '=>', h);
    console.log('tables:', (html.match(/<table/gi) || []).length, 'tr:', (html.match(/<tr/gi) || []).length);
  } catch (e) {
    console.log('\n==', url, 'ERR', String(e.message).slice(0, 100));
  }
}
