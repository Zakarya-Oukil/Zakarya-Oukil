import * as THREE from 'three';
import { writeFileSync } from 'node:fs';
import build from './src/site/themes/blueline/tracer';
import { bodyDepth, glassesDepth, headDepth } from './src/site/hero/person';
const LAYERS: Record<string, number[]> = { body: [228, 330, 600, 390], head: [424, 108, 252, 336], glasses: [440, 238, 212, 64] };
const mask = build(); mask.group.updateMatrixWorld(true);
const mats: any[] = [], meshes: any[] = [], r = (v: number) => Math.round(v * 1000) / 1000;
mask.group.traverse((o: any) => {
  if (!o.isMesh) return;
  const m = o.material; let k = mats.findIndex(x => x.ref === m);
  if (k < 0) { k = mats.length; const flat: any = {}; for (const [n, v] of Object.entries(m)) { if (v && (v as any).isColor) flat[n] = (v as any).getHexString() + ' ' + [(v as any).r, (v as any).g, (v as any).b].map(r).join(','); else if (['number', 'boolean', 'string'].includes(typeof v)) flat[n] = v; else if (v && typeof v === 'object' && ['stuff', 'look', 'beat'].includes(n)) flat[n] = v; } mats.push({ ref: m, flat }); }
  const g = o.geometry.clone().applyMatrix4(o.matrixWorld), P = g.getAttribute('position'), N = g.getAttribute('normal');
  const idx = g.index ? Array.from(g.index.array as ArrayLike<number>) : Array.from({ length: P.count }, (_, i) => i);
  meshes.push({ m: k, p: Array.from(P.array as ArrayLike<number>).map(r), n: N ? Array.from(N.array as ArrayLike<number>).map(r) : [], i: idx, flip: o.matrixWorld.determinant() < 0 });
});
const grid = (name: string, depth: (x: number, y: number) => number, cols: number, rows: number, calm = 0) => {
  const [x, y, w, h] = LAYERS[name], p: number[] = [], uv: number[] = [], i: number[] = [], C = cols + 1;
  let z = Array.from({ length: C * (rows + 1) }, (_, q) => depth(x + w * (q % C) / cols, y + h * Math.floor(q / C) / rows));
  // the model was measured row by row; under a lamp from the side its steps would show
  for (let t = 0; t < calm; t++) z = z.map((v, q) => { const a = q % C, b = Math.floor(q / C); const at = (da: number, db: number) => z[Math.min(rows, Math.max(0, b + db)) * C + Math.min(cols, Math.max(0, a + da))]; return (v * 2 + at(0, -1) + at(0, 1) + at(0, -2) + at(0, 2) + (at(-1, 0) + at(1, 0)) * .5) / 7; });
  for (let b = 0; b <= rows; b++) for (let a = 0; a <= cols; a++) {
    const px = x + w * a / cols, py = y + h * b / rows, d = z[b * C + a], k = 1 - d / 1700;       // so that the camera sees the photo as it is
    p.push(r((px - 549) * k), r((405 - py - 110) * k + 110), r(d)); uv.push(r(a / cols), r(1 - b / rows));
    if (a < cols && b < rows) { const q = b * C + a; i.push(q, q + C, q + 1, q + 1, q + C, q + C + 1); }
  }
  return { p, uv, i };
};
writeFileSync('scene.json', JSON.stringify({ mats: mats.map(m => m.flat), meshes, layers: { body: grid('body', bodyDepth, 150, 98, 40), head: grid('head', headDepth, 168, 224, 26), glasses: grid('glasses', glassesDepth, 160, 48) } }));
console.log(meshes.length, 'meshes', mats.length, 'materials'); mats.forEach((m, k) => console.log(k, meshes.filter(x => x.m === k).length, JSON.stringify(m.flat).slice(0, 260)));
