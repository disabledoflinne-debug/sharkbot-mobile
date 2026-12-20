// Mini servidor local para a cópia offline. Sem dependências: só precisa do Node.js.
// Uso: node servidor.js   (porta padrão 8000; mude com PORT=9000 node servidor.js)
const http = require('http');
const fs = require('fs');
const path = require('path');
const { exec } = require('child_process');

const ROOT = __dirname;
const PORT = Number(process.env.PORT) || 8000;
const meta = JSON.parse(fs.readFileSync(path.join(ROOT, '_meta.json'), 'utf8'));
const start = meta.startPath || '/';

function lookup(p) {
  if (meta.files[p]) return meta.files[p];
  if (p.length > 1 && p.endsWith('/') && meta.files[p.slice(0, -1)]) return meta.files[p.slice(0, -1)];
  return null;
}

function notFound(res, p) {
  res.writeHead(404, { 'Content-Type': 'text/plain; charset=utf-8', 'Access-Control-Allow-Origin': '*' });
  res.end('Não salvo offline: ' + p);
}

const server = http.createServer((req, res) => {
  let p = '/';
  try { p = decodeURIComponent(new URL(req.url, 'http://localhost').pathname); } catch (e) {}

  if (p === '/' && start !== '/') {
    res.writeHead(302, { Location: start });
    return res.end();
  }

  let entry = lookup(p);
  if (!entry && (req.headers.accept || '').includes('text/html')) entry = lookup(start); // rotas de SPA
  if (!entry) return notFound(res, p);

  const file = path.join(ROOT, entry.file);
  fs.stat(file, (err, st) => {
    if (err || !st.isFile()) return notFound(res, p);

    const headers = {
      'Content-Type': entry.type || 'application/octet-stream',
      'Access-Control-Allow-Origin': '*',
      'Cache-Control': 'no-store',
      'Accept-Ranges': 'bytes'
    };

    const m = /^bytes=(\d*)-(\d*)$/.exec(req.headers.range || '');
    if (m && (m[1] || m[2])) {
      let s, e;
      if (m[1] === '') { s = Math.max(0, st.size - Number(m[2])); e = st.size - 1; }
      else { s = Number(m[1]); e = m[2] ? Math.min(Number(m[2]), st.size - 1) : st.size - 1; }
      if (s > e || s >= st.size) {
        res.writeHead(416, { 'Content-Range': 'bytes */' + st.size });
        return res.end();
      }
      res.writeHead(206, { ...headers, 'Content-Range': `bytes ${s}-${e}/${st.size}`, 'Content-Length': e - s + 1 });
      if (req.method === 'HEAD') return res.end();
      return fs.createReadStream(file, { start: s, end: e }).pipe(res);
    }

    res.writeHead(200, { ...headers, 'Content-Length': st.size });
    if (req.method === 'HEAD') return res.end();
    fs.createReadStream(file).pipe(res);
  });
});

server.listen(PORT, '0.0.0.0', () => {
  const url = `http://localhost:${PORT}`;
  console.log(`Site offline rodando em ${url}  (Ctrl+C para parar)`);
  const cmd = process.platform === 'win32' ? `start "" "${url}"`
    : process.platform === 'darwin' ? `open "${url}"` : `xdg-open "${url}"`;
  exec(cmd, () => {});
});
