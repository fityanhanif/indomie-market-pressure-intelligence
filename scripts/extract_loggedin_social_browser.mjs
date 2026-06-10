#!/usr/bin/env node
/**
 * Logged-in Chrome social enrichment extractor via BYOB bridge.
 *
 * Uses the user's real Chrome session (cookies/login already present) to collect
 * visible public/search content for the Indomie affordability blueprint.
 * It avoids pretending this is an official API export: rows are visible-page text
 * observations from platform search pages, aligned to price pressure signals.
 */
import { createConnection } from 'node:net';
import { readFileSync, mkdirSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { join, resolve } from 'node:path';

const ROOT = resolve(new URL('..', import.meta.url).pathname.replace(/^\/(.:\/)/, '$1'));
const RAW_SOCIAL = join(ROOT, 'data', 'raw', 'social');
const RAW_STATUS = join(ROOT, 'data', 'raw', 'status');
mkdirSync(RAW_SOCIAL, { recursive: true });
mkdirSync(RAW_STATUS, { recursive: true });

const now = new Date();
const ymd = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jakarta' }).format(now);
const stamp = ymd.replaceAll('-', '');

const THEMES = [
  'indomie mahal',
  'harga indomie naik',
  'indomie makin mahal',
  'mie instan mahal',
  'indomie kecil',
  'indomie shrinkflation',
  'anak kos indomie mahal',
  'indomie goceng',
];

const PLATFORMS = [
  {
    platform: 'X/Twitter',
    urls: THEMES.slice(0, 6).map(q => `https://x.com/search?q=${encodeURIComponent(q)}&src=typed_query&f=live`),
  },
  {
    platform: 'TikTok',
    urls: THEMES.slice(0, 5).map(q => `https://www.tiktok.com/search?q=${encodeURIComponent(q)}`),
  },
  {
    platform: 'Instagram',
    urls: THEMES.slice(0, 5).map(q => `https://www.instagram.com/explore/search/keyword/?q=${encodeURIComponent(q)}`),
  },
  {
    platform: 'Threads',
    urls: THEMES.slice(0, 5).map(q => `https://www.threads.net/search?q=${encodeURIComponent(q)}`),
  },
  {
    platform: 'Facebook',
    urls: THEMES.slice(0, 5).map(q => `https://www.facebook.com/search/posts?q=${encodeURIComponent(q)}`),
  },
];

function bridgeSocket() {
  const p = join(homedir(), '.byob', 'bridges.json');
  const reg = JSON.parse(readFileSync(p, 'utf-8'));
  if (!reg.length) throw new Error('BYOB bridge registry is empty');
  return reg[0].socket;
}
const pipePath = bridgeSocket();

function stripChunked(bodyRaw) {
  let s = bodyRaw.trim();
  // Bridge usually returns one HTTP chunk: <hex>\r\n<json>\r\n0\r\n\r\n.
  // Use a tolerant single/multi-chunk decoder; fall back to header/footer stripping.
  if (/^[0-9a-fA-F]+\r?\n/.test(s)) {
    let cur = s;
    let out = '';
    let ok = false;
    while (cur.length) {
      const m = cur.match(/^([0-9a-fA-F]+)\r?\n/);
      if (!m) break;
      const n = parseInt(m[1], 16);
      cur = cur.slice(m[0].length);
      if (n === 0) { ok = true; break; }
      if (cur.length < n) break;
      out += cur.slice(0, n);
      cur = cur.slice(n).replace(/^\r?\n/, '');
      ok = true;
    }
    if (ok && out.trim().startsWith('{')) return out.trim();
    s = s.replace(/^[0-9a-fA-F]+\r?\n/, '').replace(/\r?\n0\r?\n?\r?\n?$/, '').trim();
  }
  return s;
}

function api(method, path, body = null, timeoutMs = 90000) {
  return new Promise((resolvePromise, reject) => {
    const client = createConnection(pipePath);
    let raw = '';
    const timer = setTimeout(() => {
      client.destroy();
      reject(new Error(`timeout ${method} ${path}`));
    }, timeoutMs);
    client.on('connect', () => {
      const bodyStr = body ? JSON.stringify(body) : '';
      let req = `${method} ${path} HTTP/1.1\r\nHost: localhost\r\nConnection: close\r\n`;
      if (bodyStr) req += `Content-Type: application/json\r\nContent-Length: ${Buffer.byteLength(bodyStr)}\r\n`;
      req += '\r\n' + bodyStr;
      client.write(req);
    });
    client.on('data', chunk => raw += chunk.toString('utf-8'));
    client.on('end', () => {
      clearTimeout(timer);
      const headerEnd = raw.indexOf('\r\n\r\n');
      const bodyRaw = headerEnd >= 0 ? raw.slice(headerEnd + 4) : raw;
      const bodyText = stripChunked(bodyRaw);
      try { resolvePromise(JSON.parse(bodyText)); }
      catch { resolvePromise({ raw: bodyText }); }
    });
    client.on('error', e => { clearTimeout(timer); reject(e); });
  });
}

function unwrap(obj) {
  if (obj && typeof obj.result === 'string') {
    try { return JSON.parse(obj.result); } catch { return obj; }
  }
  return obj;
}
function sleep(ms) { return new Promise(r => setTimeout(r, ms)); }
function csvEscape(v) {
  const s = String(v ?? '');
  return /[",\n\r]/.test(s) ? `"${s.replaceAll('"', '""')}"` : s;
}
function writeCsv(path, rows) {
  const headers = Object.keys(rows[0] ?? { scrape_date: '' });
  const lines = [headers.join(',')];
  for (const row of rows) lines.push(headers.map(h => csvEscape(row[h])).join(','));
  writeFileSync(path, lines.join('\n'), 'utf-8');
}

const STOP = new Set([
  'Untuk melihat pintasan papan ketik, tekan tanda tanya','Penyaring pencarian','Populer','Terbaru','Orang','Media','Daftar','Beranda','Jelajahi','Notifikasi','Obrolan','Grok','Premium','Profil','Lainnya','Tampilkan lebih banyak','Sedang tren dalam topik Indonesia','Persyaratan Layanan','Kebijakan Privasi','Kebijakan Penggunaan Kuki','Aksesibilitas','Instagram','Threads','Facebook','TikTok','YouTube','Log in','Login','Masuk','Daftar','Search','Cari','Home','Explore','For You','Following','Ikuti','Komentar','Bagikan','Suka'
]);
const PRICE_WORDS = /(indomie|mie|mi instan|instant noodle|mahal|harga|naik|kecil|goceng|inflasi|shrink|hemat|promo|anak kos|rupiah|gandum)/i;
const PRICE_PAIN = /(mahal|naik|kemahalan|kecil|menyusut|shrink|inflasi|goceng|berat|ga murah|gak murah|tidak murah)/i;
const POSITIVE = /(murah|hemat|promo|worth|enak|favorit|value)/i;

function label(text) {
  const neg = (text.match(new RegExp(PRICE_PAIN.source, 'ig')) || []).length;
  const pos = (text.match(new RegExp(POSITIVE.source, 'ig')) || []).length;
  if (neg > pos) return 'price_pain';
  if (pos > neg) return 'positive_or_value';
  return 'neutral_or_unclear';
}

function snippetsFromText(platform, url, text) {
  const lines = String(text || '').split(/\n+/).map(s => s.trim()).filter(Boolean);
  const rows = [];
  const seen = new Set();
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (line.length < 8 || line.length > 280) continue;
    if (STOP.has(line)) continue;
    const context = lines.slice(Math.max(0, i - 3), Math.min(lines.length, i + 4)).join(' ');
    if (!PRICE_WORDS.test(context)) continue;
    if (!PRICE_WORDS.test(line) && line.length < 20) continue;
    const normalized = context.toLowerCase().replace(/\s+/g, ' ').slice(0, 260);
    if (seen.has(normalized)) continue;
    seen.add(normalized);
    rows.push({
      scrape_date: ymd,
      platform,
      record_type: 'logged_in_visible_snippet',
      source_method: 'byob_logged_in_chrome_search',
      source_url: url,
      text: context.slice(0, 500),
      sentiment_label: label(context),
      blueprint_topic: 'indomie_affordability_price_pressure',
    });
    if (rows.length >= 45) break;
  }
  return rows;
}

async function main() {
  const rows = [];
  const status = [];
  let tabs = await api('GET', '/tabs');
  console.log('BYOB tabs ok');
  for (const p of PLATFORMS) {
    for (const url of p.urls) {
      const started = Date.now();
      try {
        const nav = unwrap(await api('POST', '/navigate', { url, newTab: false }, 90000));
        await sleep(p.platform === 'X/Twitter' ? 8000 : 6500);
        // Scroll once/twice to force lazy loading.
        const tabId = nav?.tabId || nav?.result?.tabId || undefined;
        if (tabId) {
          await api('POST', '/scroll', { tabId, to: 'bottom' }, 30000).catch(() => null);
          await sleep(2500);
          await api('POST', '/scroll', { tabId, to: 'bottom' }, 30000).catch(() => null);
          await sleep(2000);
        }
        const readBody = { url, screens: 5, timeoutSec: 60, reuseTab: true };
        const read = unwrap(await api('POST', '/read', readBody, 120000));
        const text = read?.text || read?.result?.text || read?.data?.text || read?.raw || JSON.stringify(read).slice(0, 200000);
        const extracted = snippetsFromText(p.platform, url, text);
        rows.push(...extracted);
        status.push({ scrape_date: ymd, platform: p.platform, method: 'byob_logged_in_chrome_search', url, status: 'ok', rows_returned: extracted.length, elapsed_ms: Date.now() - started, notes: 'Visible text extracted from logged-in Chrome session; not official API.' });
        console.log(`${p.platform}: ${extracted.length} rows from ${url}`);
      } catch (e) {
        status.push({ scrape_date: ymd, platform: p.platform, method: 'byob_logged_in_chrome_search', url, status: 'error', rows_returned: 0, elapsed_ms: Date.now() - started, notes: `${e.name}: ${e.message}` });
        console.error(`${p.platform} ERROR ${url}: ${e.message}`);
      }
    }
  }
  // Dedupe by platform + text.
  const deduped = [];
  const seen = new Set();
  for (const r of rows) {
    const key = `${r.platform}|${r.text.toLowerCase().replace(/\s+/g, ' ').slice(0, 220)}`;
    if (!seen.has(key)) { seen.add(key); deduped.push(r); }
  }
  const out = join(RAW_SOCIAL, `social_loggedin_browser_${stamp}.csv`);
  const statusOut = join(RAW_STATUS, `social_loggedin_browser_status_${stamp}.csv`);
  writeCsv(out, deduped.length ? deduped : [{ scrape_date: ymd, platform: '', record_type: '', source_method: '', source_url: '', text: '', sentiment_label: '', blueprint_topic: '' }]);
  writeCsv(statusOut, status.length ? status : [{ scrape_date: ymd, platform: '', method: '', url: '', status: 'empty', rows_returned: 0, elapsed_ms: 0, notes: '' }]);
  const byPlatform = Object.fromEntries(PLATFORMS.map(p => [p.platform, deduped.filter(r => r.platform === p.platform).length]));
  const byLabel = deduped.reduce((a, r) => (a[r.sentiment_label] = (a[r.sentiment_label] || 0) + 1, a), {});
  console.log(JSON.stringify({ out, statusOut, rows: deduped.length, byPlatform, byLabel }, null, 2));
}

main().catch(e => { console.error(e); process.exit(1); });
