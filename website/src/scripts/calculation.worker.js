const CDN = 'https://cdn.jsdelivr.net/pyodide/v0.27.7/full/';
const DE421_SHA256 = '08b20db2ae22488650641c5a9033e5bfda4b1c4b440cfeaf20f621cfa18ecdb3';
const wheels = [
  'jplephem-2.24-py3-none-any.whl',
  'sgp4-2.25-py3-none-any.whl',
  'skyfield-1.54-py3-none-any.whl',
];

let runtime;
let catalogue;

async function fetchFile(runtime, directory, name) {
  const response = await fetch(new URL(name, directory));
  if (!response.ok) throw new Error(`Could not load ${name} (HTTP ${response.status}).`);
  runtime.FS.writeFile(`/azimuth-data/${name}`, new Uint8Array(await response.arrayBuffer()));
}

async function matchesChecksum(bytes, expected) {
  const digest = new Uint8Array(await crypto.subtle.digest('SHA-256', bytes));
  return Array.from(digest, (byte) => byte.toString(16).padStart(2, '0')).join('') === expected;
}

async function loadVerifiedFile(directory, { name, label, checksum, cacheName }) {
  const url = new URL(name, directory);
  url.searchParams.set('sha256', checksum);
  const cache = await self.caches?.open(cacheName).catch(() => undefined);
  const cached = await cache?.match(url.href).catch(() => undefined);
  if (cached) {
    const bytes = await cached.arrayBuffer().catch(() => undefined);
    if (bytes && await matchesChecksum(bytes, checksum)) return new Uint8Array(bytes);
    await cache.delete(url.href).catch(() => undefined);
  }
  const response = await fetch(url, { cache: 'reload' });
  if (!response.ok) throw new Error(`Could not load ${label} (HTTP ${response.status}).`);
  const bytes = await response.arrayBuffer();
  if (!await matchesChecksum(bytes, checksum)) {
    throw new Error(`${label} failed its SHA-256 integrity check. Try again to reload it.`);
  }
  await cache?.put(url.href, new Response(bytes)).catch(() => undefined);
  return new Uint8Array(bytes);
}

async function loadCatalogue(directory) {
  const manifest = await fetch(new URL('hipparcos.sha256', directory), { cache: 'no-cache' });
  if (!manifest.ok) throw new Error(`Could not load the Hipparcos version (HTTP ${manifest.status}).`);
  const checksum = (await manifest.text()).trim();
  if (!/^[0-9a-f]{64}$/.test(checksum)) throw new Error('The Hipparcos version is invalid.');
  return loadVerifiedFile(directory, {
    name: 'hipparcos.bin', label: 'the Hipparcos catalogue', checksum,
    cacheName: 'astronomical-azimuth-hipparcos-v1',
  });
}

async function initialize(directory) {
  const { loadPyodide } = await import(/* @vite-ignore */ `${CDN}pyodide.mjs`);
  const python = await loadPyodide({ indexURL: CDN });
  python.FS.mkdir('/azimuth-data');
  await Promise.all([
    python.loadPackage(['numpy', 'certifi', ...wheels.map((wheel) => new URL(wheel, directory).href)]),
    fetchFile(python, directory, 'azimuth.py'),
    loadVerifiedFile(directory, {
      name: 'de421.bsp', label: 'DE421', checksum: DE421_SHA256,
      cacheName: 'astronomical-azimuth-ephemeris-v1',
    }).then((bytes) => python.FS.writeFile('/azimuth-data/de421.bsp', bytes)),
  ]);
  python.runPython(`
import json, sys
sys.path.insert(0, '/azimuth-data')
from azimuth import browser_engine
`);
  return python;
}

self.onmessage = async ({ data: { id, directory, request } }) => {
  try {
    runtime ??= initialize(directory).catch((error) => { runtime = undefined; throw error; });
    if (request === null || request.mode === 'stars') {
      catalogue ??= Promise.all([runtime, loadCatalogue(directory)])
        .then(([python, bytes]) => python.FS.writeFile('/azimuth-data/hipparcos.bin', bytes))
        .catch((error) => {
          catalogue = undefined;
          throw error;
        });
      await catalogue;
      if (request === null) {
        self.postMessage({ id, result: null });
        return;
      }
    }
    const python = await runtime;
    // This block is synchronous within the worker and each request has its own reply ID.
    python.globals.set('request_json', JSON.stringify(request));
    const reply = python.runPython(`
def calculate_request(raw):
    try:
        return json.dumps({'result': browser_engine().calculate(json.loads(raw))}, allow_nan=False)
    except ValueError as exc:
        return json.dumps({'error': str(exc)})
calculate_request(request_json)
`);
    self.postMessage({ id, ...JSON.parse(reply) });
  } catch (error) {
    console.error(error);
    const message = error.type ? 'The astronomy engine returned an unexpected error.' : error.message;
    self.postMessage({ id, error: `Calculation unavailable. ${message}` });
  }
};
