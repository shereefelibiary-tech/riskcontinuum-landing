import * as ort from './ort.wasm.min.mjs';
ort.env.wasm.numThreads = 1; ort.env.wasm.wasmPaths = new URL('./', import.meta.url).href;
const say = (kind, data) => postMessage({ kind, ...data });
const load = async (info, store) => {
  const all = new Uint8Array(info.bytes); let at = 0, saved = 0;
  for (const [name, size] of info.parts) {
    let r = store && await store.match(name).catch(() => null);
    if (r) saved++; else { r = await fetch(name); if (!r.ok) throw Error(`Could not download ${name} (${r.status})`); if (store) await store.put(name, r.clone()).catch(() => {}); }
    const b = new Uint8Array(await r.arrayBuffer()); if (b.length !== size) throw Error(`${name} arrived incomplete`);
    all.set(b, at); at += size; say('download', { done: at, total: info.bytes });
  }
  const hash = [...new Uint8Array(await crypto.subtle.digest('SHA-256', all))].map(x => x.toString(16).padStart(2, '0')).join('');
  if (hash !== info.sha256) { await caches.delete('reader-test').catch(() => {}); throw Error('The downloaded file does not match the original, so it was not used'); }
  return { all, saved: saved === info.parts.length };
};
onmessage = async () => {
  try {
    const info = await (await fetch('test.json')).json(); let t = performance.now();
    const store = self.caches ? await caches.open('reader-test').catch(() => null) : null;
    const { all, saved } = await load(info, store); const downloadMs = performance.now() - t; t = performance.now();
    say('starting', {}); const s = await ort.InferenceSession.create(all, { executionProviders: ['wasm'] }); const startMs = performance.now() - t;
    const times = []; let same = 0;
    for (const [i, r] of info.reports.entries()) {
      let ok = true; const t0 = performance.now();
      for (const a of r.asks) {
        const n = a.t.length, q = performance.now();
        const ids = new ort.Tensor('int64', BigInt64Array.from(a.t, BigInt), [1, n]), mask = new ort.Tensor('int64', new BigInt64Array(n).fill(1n), [1, n]);
        const v = (await s.run({ input_ids: ids, attention_mask: mask })).logits.data; times.push(performance.now() - q);
        const e = a.ids.map(x => Math.exp(v[x])), sum = e.reduce((x, y) => x + y); if (e.some((x, k) => Math.abs(x / sum - a.p[k]) > .02)) ok = false;
      }
      same += ok; say('report', { i, n: info.reports.length, title: r.title, text: r.text, said: ok ? r.said : 'Different answer from the original', ok, ms: performance.now() - t0 });
    }
    times.sort((a, b) => a - b); say('done', { saved, downloadMs, startMs, same, n: info.reports.length, questions: times.length, middle: times[times.length >> 1], slowest: times.at(-1) });
  } catch (e) { say('failed', { why: String(e.message || e) }); }
};
