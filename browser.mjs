import { spawn, execFileSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { createServer } from 'node:http';
import { mkdtemp, mkdir, readFile, rm, writeFile } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { setTimeout } from 'node:timers/promises';

const width = 560;
const height = 350;
const components = ['status', 'dismiss'];
const states = ['idle', 'pressed'];
const filenames = new Set(['/index.html', '/base.css', '/status.css', '/dismiss.css']);
const app = process.cwd();
const [action, destination, reference, selected] = process.argv.slice(2);

function sha(content) {
  return createHash('sha256').update(content).digest('hex');
}

async function serve() {
  const server = createServer(async (req, res) => {
    if (!filenames.has(req.url)) {
      res.writeHead(404).end();
      return;
    }
    try {
      const content = await readFile(path.join(app, req.url.slice(1)));
      const mime = req.url.endsWith('.css') ? 'text/css' : 'text/html';
      res.writeHead(200, { 'Content-Type': mime, 'Cache-Control': 'no-store' }).end(content);
    } catch {
      res.writeHead(500).end();
    }
  });
  await new Promise((resolve, reject) => {
    server.on('error', reject);
    server.listen(0, '127.0.0.1', resolve);
  });
  return server;
}

async function openCamera(browserDir) {
  const portFile = path.join(browserDir, 'DevToolsActivePort');
  let endpoint;
  for (let n = 0; n < 100; n++) {
    try {
      endpoint = (await readFile(portFile, 'utf8')).split('\n')[0];
      if (endpoint) break;
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
    }
    await setTimeout(100);
  }
  if (!endpoint) throw new Error('The fixture Chrome endpoint did not start');
  const targets = await (await fetch(`http://127.0.0.1:${endpoint}/json/list`)).json();
  const pages = targets.filter(target => target.type === 'page' && target.url === 'about:blank');
  if (pages.length !== 1) throw new Error(`Expected one owned blank camera, received ${pages.length}`);
  const socket = new WebSocket(pages[0].webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    socket.addEventListener('open', resolve, { once: true });
    socket.addEventListener('error', reject, { once: true });
  });
  let id = 0;
  const pending = new Map();
  socket.addEventListener('message', ({data}) => {
    const frame = JSON.parse(data);
    const waiter = pending.get(frame.id);
    if (!waiter) return;
    pending.delete(frame.id);
    clearTimeout(waiter.timer);
    if (frame.error) waiter.reject(new Error(JSON.stringify(frame.error)));
    else waiter.resolve(frame.result);
  });
  const call = (method, params = {}) => new Promise((resolve, reject) => {
    const requestId = ++id;
    const timer = globalThis.setTimeout(() => {
      pending.delete(requestId);
      reject(new Error(`CDP timeout for ${method}`));
    }, 6000);
    pending.set(requestId, { resolve, reject, timer });
    socket.send(JSON.stringify({ id: requestId, method, params }));
  });
  return { socket, call };
}

async function waitForPage(call, url) {
  for (let n = 0; n < 100; n++) {
    const page = await call('Runtime.evaluate', {
      expression: `location.href === ${JSON.stringify(url)} && document.readyState === 'complete' && !!document.querySelector('[data-app="dispatch-fixture"]')`,
      returnByValue: true,
    });
    if (page.result.value) return;
    await setTimeout(50);
  }
  throw new Error('Expected fixture DOM marker was absent');
}

async function capture(outputs) {
  const server = await serve();
  const browserDir = await mkdtemp(path.join(tmpdir(), 'parity-camera-'));
  const chrome = spawn(process.env.PSTACK_CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', [
    '--headless=new', '--no-first-run', '--disable-sync', '--disable-background-networking',
    '--disable-features=OptimizationHints,MediaRouter', '--remote-debugging-port=0',
    `--user-data-dir=${browserDir}`, 'about:blank',
  ], { stdio: 'ignore' });
  let camera;
  const closed = new Promise(resolve => {
    chrome.once('close', resolve);
    chrome.once('error', resolve);
  });
  try {
    camera = await openCamera(browserDir);
    const {call} = camera;
    const product = await call('Browser.getVersion');
    const url = `http://127.0.0.1:${server.address().port}/index.html`;
    await call('Page.enable');
    await call('Emulation.setDeviceMetricsOverride', {width, height, deviceScaleFactor: 1, mobile: false});
    await call('Emulation.setEmulatedMedia', {features: [{name: 'prefers-reduced-motion', value: 'reduce'}]});
    const results = [];
    for (const component of outputs) {
      await call('Page.navigate', {url});
      await waitForPage(call, url);
      const selector = `[data-component=${component}]`;
      const target = `document.querySelector(${JSON.stringify(selector)})`;
      await call('Runtime.evaluate', {expression: `${target}.querySelector('button').focus()`, returnByValue: true});
      for (const state of states) {
        if (state === 'pressed') {
          await call('Input.dispatchKeyEvent', {type: 'keyDown', key: ' ', code: 'Space', windowsVirtualKeyCode: 32});
          await call('Input.dispatchKeyEvent', {type: 'keyUp', key: ' ', code: 'Space', windowsVirtualKeyCode: 32});
        }
        const dom = await call('Runtime.evaluate', {expression: `(() => {
          const element = ${target};
          const button = element.querySelector('button');
          const rect = element.getBoundingClientRect();
          return {camera: [innerWidth, innerHeight, devicePixelRatio], pressed: button.getAttribute('aria-pressed'),
            active: document.activeElement === button, name: button.textContent,
            clip: {x: rect.x, y: rect.y, width: rect.width, height: rect.height, scale: 1}};
        })()`, returnByValue: true});
        const data = dom.result.value;
        if (!data.active || data.pressed !== String(state === 'pressed') || String(data.camera) !== `${width},${height},1`) {
          throw new Error(`Wrong real browser state: ${JSON.stringify(data)}`);
        }
        const shot = await call('Page.captureScreenshot', {format: 'png', fromSurface: true, clip: data.clip});
        const image = Buffer.from(shot.data, 'base64');
        const file = `${component}-${state}.png`;
        await writeFile(path.join(destination, file), image, {flag:'wx'});
        results.push({component, state, file, png_sha256: sha(image), ...data});
      }
    }
    return {browser: product.product, viewport: [width, height, 1], states: results};
  } finally {
    camera?.socket.close();
    chrome.kill();
    const ended = await Promise.race([closed.then(() => true), setTimeout(3000, false, {ref: false})]);
    if (!ended) {
      chrome.kill('SIGKILL');
      await closed;
    }
    await new Promise(resolve => server.close(resolve));
    await rm(browserDir, {force:true, recursive:true});
  }
}

function rgba(file) {
  return execFileSync('ffmpeg', ['-v', 'error', '-i', file, '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], {maxBuffer: 2_000_000});
}

async function main() {
  if (!['baseline', 'compare'].includes(action) || !destination || (action === 'compare' && !reference) ||
      (selected && !components.includes(selected))) throw new Error('Usage: browser.mjs baseline OUT | compare OUT BASE [component]');
  const outputs = selected ? [selected] : components;
  let baseline;
  if (action === 'compare') {
    baseline = JSON.parse(await readFile(path.join(reference, 'camera.json')));
    for (const item of baseline.states) {
      if (sha(await readFile(path.join(reference, item.file))) !== item.png_sha256) {
        throw new Error(`Frozen baseline digest mismatch for ${item.file}`);
      }
    }
  }
  await mkdir(destination);
  const current = await capture(outputs);
  if (baseline && (baseline.browser !== current.browser || String(baseline.viewport) !== String(current.viewport))) {
    throw new Error('Frozen baseline and candidate use a different camera');
  }
  for (const item of current.states) {
    if (!baseline) continue;
    const original = baseline.states.find(record => record.file === item.file);
    if (!original || JSON.stringify(original.clip) !== JSON.stringify(item.clip)) throw new Error(`Camera clip changed for ${item.file}`);
    const before = rgba(path.join(reference, item.file));
    const after = rgba(path.join(destination, item.file));
    if (before.length !== after.length || after.length !== item.clip.width * item.clip.height * 4) {
      throw new Error(`Unexpected image shape for ${item.file}`);
    }
    let unequal = 0;
    let minX = item.clip.width;
    let minY = item.clip.height;
    let maxX = -1;
    let maxY = -1;
    for (let offset = 0; offset < before.length; offset += 4) {
      if (before.readUInt32BE(offset) === after.readUInt32BE(offset)) continue;
      unequal++;
      const pixel = offset / 4;
      const x = pixel % item.clip.width;
      const y = Math.floor(pixel / item.clip.width);
      minX = Math.min(minX, x);
      minY = Math.min(minY, y);
      maxX = Math.max(maxX, x);
      maxY = Math.max(maxY, y);
    }
    item.changed_pixels = unequal;
    item.changed_box = unequal ? [minX, minY, maxX, maxY] : null;
  }
  await writeFile(path.join(destination, 'camera.json'), `${JSON.stringify(current, null, 2)}\n`, {flag:'wx'});
  console.log(JSON.stringify(current));
  if (current.states.some(item => item.changed_pixels > 0)) process.exitCode = 1;
}

main().catch(error => {
  console.error(error.message);
  process.exitCode = 2;
});
