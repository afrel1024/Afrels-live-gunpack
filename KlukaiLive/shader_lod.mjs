// Offline only. Input and output use the same big-endian v7 format.
import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
const {MeshoptSimplifier: opt} = await import(pathToFileURL(process.argv[2]));
await opt.ready;
const src = fs.readFileSync(process.argv[3]);
const parts = src.readInt32BE(4);
let at = 12 + parts * 12;
for (let n = 0; n < 3; ++n) at += 8 + src.readInt32BE(at + 4) * parts * 36;
const batches = src.readInt32BE(at);
at += 4;
const output = [src.subarray(0, at)];
let before = 0, after = 0;

// Only merge vertices with identical position AND UV. Preserve seams, part
// boundaries and material ownership, and use the original flat normal policy.
function reduce(data, count, optic) {
    const vertices = [], uv = [], keys = new Map(), ids = new Uint32Array(count * 3);
    for (let i = 0; i < ids.length; ++i) {
        const start = Math.floor(i / 3) * 72 + 12 + (i % 3) * 20;
        const key = data.toString('hex', start, start + 20);
        let idx = keys.get(key);
        if (idx === undefined) {
            idx = keys.size;
            keys.set(key, idx);
            for (let j = 0; j < 5; ++j) (j < 3 ? vertices : uv).push(data.readFloatBE(start + j * 4));
        }
        ids[i] = idx;
    }
    let lock = null;
    if (optic) {
        // +Z is forward. The rear rim is close enough to fill the screen at ADS.
        let min = Infinity, max = -Infinity;
        for (let i = 2; i < vertices.length; i += 3) {
            min = Math.min(min, vertices[i]);
            max = Math.max(max, vertices[i]);
        }
        lock = new Uint8Array(keys.size);
        for (let i = 0; i < lock.length; ++i)
            if (vertices[3 * i + 2] < min + 0.25 * (max - min)) lock[i] = 1;
    }
    const [indices] = opt.simplifyWithAttributes(ids, Float32Array.from(vertices), 3,
        Float32Array.from(uv), 2, [1.5, 1.5], lock, Math.ceil(count * 0.28) * 3, 0.003, []);
    if (!indices.length || indices.length >= ids.length) return data;
    const out = Buffer.alloc(indices.length * 24);
    let off = 0;
    for (let i = 0; i < indices.length; i += 3) {
        const a = indices[i] * 3, b = indices[i + 1] * 3, c = indices[i + 2] * 3;
        const ab = [0, 1, 2].map(k => vertices[b + k] - vertices[a + k]);
        const ac = [0, 1, 2].map(k => vertices[c + k] - vertices[a + k]);
        const normal = [0, 1, 2].map(k => ab[(k+1)%3]*ac[(k+2)%3] - ab[(k+2)%3]*ac[(k+1)%3]);
        const length = Math.hypot(...normal);
        if (length < 1e-12) continue;
        for (const n of normal) off = out.writeFloatBE(n / length, off);
        for (let j = i; j < i + 3; ++j) {
            const v = indices[j];
            for (let k = 0; k < 3; ++k) off = out.writeFloatBE(vertices[v * 3 + k], off);
            for (let k = 0; k < 2; ++k) off = out.writeFloatBE(uv[v * 2 + k], off);
        }
    }
    return off ? out.subarray(0, off) : data;
}
for (let i = 0; i < batches; ++i) {
    const header = Buffer.from(src.subarray(at, at + 16));
    const part = header.readInt32BE(0), tex = header.readInt32BE(4);
    const role = header.readInt32BE(8), count = header.readInt32BE(12);
    at += 16;
    const data = src.subarray(at, at + count * 72);
    at += data.length;
    // Keep animated pixels, glass, arms and the reticle bit-for-bit identical.
    const keep = role || [1, 3, 16].includes(tex) || [5, 6, 8].includes(part) || count < 350;
    const result = keep ? data : reduce(data, count, tex === 26 && part === 1);
    before += count;
    after += result.length / 72;
    header.writeInt32BE(result.length / 72, 12);
    output.push(header, result);
}
if (at !== src.length || after >= before) throw Error('Invalid shader mesh');
console.log('Shader geometry:', before, '->', after, 'triangles');
fs.writeFileSync(process.argv[4], Buffer.concat(output));
