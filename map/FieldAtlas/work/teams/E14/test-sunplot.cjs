// Run with Node from any directory. No DOM, WebGL or third-party modules.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const read = file => fs.readFileSync(path.resolve(__dirname, file), 'utf8');
const source = read('../../atlas/scene.js').match(/function sunPosition\([^]*?\n}/)[0];
class V { constructor(x, y, z) { Object.assign(this, {x, y, z}); } }
const model = vm.runInNewContext('(' + source + ')', {V});
const window = {};
vm.runInNewContext(read('sunplot.js'), {window});
const draw = window.drawTavdaSunPlot;
let samples = 0;
function position(d, m) {
  assert(Number.isInteger(m) && m >= 0 && m < 1440);
  samples++;
  return model(d, m);
}
const dates = ['2026-06-21', '2026-09-20', '2026-12-21'];
let checked = 0, maxError = 0;
for (const row of read('../../../SolarDraft/Horizons.csv').trim().split(/\r?\n/)) {
  const [stamp, , , ref] = row.split(',');
  const day = dates.indexOf(stamp.slice(0, 10));
  if (day < 0 || stamp.slice(17, 19) !== '00') continue;
  const minute = Number(stamp.slice(11, 13)) * 60 + Number(stamp.slice(14, 16));
  const error = Math.abs(model(day, minute).el - Number(ref));
  maxError = Math.max(error, maxError);
  assert(error < 0.01, stamp);
  checked++;
}
assert(checked >= 10);
const events = [
  [224.54537, 761, 1296.83679, 55.39205, '03:45', '12:41', '21:37'],
  [385.11032, 752, 1118.38933, 33.00579, '06:25', '12:32', '18:38'],
  [572.86083, 757, 940.87693, 8.52233, '09:33', '12:37', '15:41']
];
let ops, points, depth = 0;
const ctx = {
  save() { depth++; }, restore() { depth--; },
  setTransform(a,b,c,d) { assert.equal(a, canvas.width / canvas.clientWidth); assert.equal(d, canvas.height / 164); },
  beginPath() { points = []; },
  moveTo(x,y) { points.push([x,y]); }, lineTo(x,y) { points.push([x,y]); },
  stroke() { ops.push(['line', this.strokeStyle, points, this.lineWidth]); },
  arc(x,y,r) { points = [x,y,r]; },
  fill() { ops.push(['dot', this.fillStyle, ...points]); },
  fillRect(...rect) { ops.push(['rect', this.fillStyle, ...rect]); },
  fillText(...args) { ops.push(['text', this.fillStyle, ...args, this.textAlign, this.font]); }
};
const canvas = {style:{}, getContext:type => type === '2d' && ctx, setAttribute(k,v) {this[k]=v;}};
const near = (a,b) => assert(Math.abs(a-b) < 0.0001, a + ' vs ' + b);
const preview = [];
let frames = 0;
for (const [d, [rise,noon,set,peak,r,n,s]] of events.entries()) {
  near(model(d,noon).el, peak);
  for (const w of [280, 339, 340, 379, 380, 474, 475, 760]) {
    canvas.clientWidth = w;
    for (const m of [0, Math.floor(rise), Math.ceil(rise), 720, noon, Math.floor(set), Math.ceil(set), 1439]) {
      ops = [];
      window.devicePixelRatio = [1,1.25,2][frames++ % 3];
      draw(canvas,d,m,position);
      assert.equal(depth,0);
      assert.equal(canvas.width, Math.round(w * window.devicePixelRatio));
      assert.equal(canvas.height, Math.round(164 * window.devicePixelRatio));
      assert.equal(canvas.style.height, '164px');
      const el = model(d,m).el;
      const labels = ops.filter(a => a[0] === 'text').map(a => a[2]);
      assert.deepEqual(labels.slice(-3), ['Rise '+r, 'Noon '+n, 'Set '+s]);
      assert(labels[0].endsWith(el.toFixed(1)+'°'));
      assert(labels[1].startsWith(el >= 0 ? 'Daylight' : 'Night'));
      assert(canvas['aria-label'].includes(n));
      const x = t => 37 + (w - 52) * t / 1440;
      const y = h => 33 + (60 - 20*d - h) * 74/80;
      const dots = ops.filter(a => a[0] === 'dot' && a[1] === '#ffbe63');
      assert.equal(dots.length,3);
      [rise,noon,set].forEach((t,i) => {
        near(dots[i][2],x(t));
        near(dots[i][3],y(i === 1 ? peak : 0));
      });
      const probe = ops.filter(a => a[0] === 'dot').at(-1);
      near(probe[2], x(m)); near(probe[3], y(el));
      const curves = ops.filter(a => a[0] === 'line' && a[2].length > 2);
      assert.equal(curves.length,3);
      for (const [, , pts] of curves) for (const [px,py] of pts) {
        assert(px >= 37 && px <= w-15 && py >= 33 && py <= 107);
      }
      if ([280,760].includes(w) && m === [720,0,1439][d]) preview.push([w,ops]);
    }
  }
}
assert.equal(samples,4320);
if (process.argv.includes('--preview')) console.log(JSON.stringify(preview));
else console.log({frames, samples, horizonsRows:checked, maxElevationErrorDegrees:maxError});
