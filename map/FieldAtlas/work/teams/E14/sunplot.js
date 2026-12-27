// The host sets the canvas CSS width and redraws after changes to time, date or size.
(() => {
  'use strict';
  const days = new WeakMap();
  const amber = '#ffbe63', mint = '#76d7be', ink = '#0c181f', pale = '#aec0c7';
  const pad = n => String(n).padStart(2, '0');
  function clock(t) {
    const m = Math.round(t);
    return pad(Math.floor(m / 60)) + ':' + pad(m % 60);
  }

  // The atlas dates each have one daylight interval. Use only integer local minutes.
  function profile(sunPosition, day) {
    if (!days.has(sunPosition)) days.set(sunPosition, []);
    const cache = days.get(sunPosition);
    if (cache[day]) return cache[day];

    const el = new Float64Array(1440);
    let noon = 0, rise, set, low = Infinity;
    for (let m = 0; m < el.length; m++) {
      const h = el[m] = sunPosition(day, m).el;
      if (h > el[noon]) noon = m;
      low = Math.min(low, h);
      if (m && (h >= 0) !== (el[m - 1] >= 0)) {
        // Interpolate the solar centre's geometric crossing between adjacent samples.
        const crossing = m - h / (h - el[m - 1]);
        if (h >= 0) rise = crossing;
        else set = crossing;
      }
    }
    const min = 20 * Math.floor((low - 3) / 20);
    const max = 20 * Math.ceil((el[noon] + 3) / 20);
    return cache[day] = {el, rise, noon, set, min, max};
  }

  window.drawTavdaSunPlot = function drawTavdaSunPlot(canvas, day, minute, sunPosition) {
    const w = canvas.clientWidth, h = 164;
    if (!w) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    const ratio = window.devicePixelRatio || 1;
    const width = Math.round(w * ratio), height = Math.round(h * ratio);
    if (canvas.style) canvas.style.height = h + 'px';
    if (canvas.width !== width) canvas.width = width;
    if (canvas.height !== height) canvas.height = height;

    const {el, rise, noon, set, min, max} = profile(sunPosition, day);
    const left = 37, right = w - 15, top = 33, bottom = 107;
    const x = t => left + (right - left) * t / 1440;
    const y = a => top + (bottom - top) * (max - a) / (max - min);
    const horizon = y(0), probe = x(minute), altitude = el[minute];
    const phase = altitude >= 0 ? 'Daylight' : 'Night';
    const angle = altitude.toFixed(1) + '°';
    const night = '#94b4d7';
    const mono = 'Consolas, monospace';
    function label(text, px, py, color, align = 'center', font = '12px ' + mono) {
      ctx.font = font;
      ctx.textAlign = align;
      ctx.fillStyle = color;
      ctx.fillText(text, px, py);
    }
    function line(x1, y1, x2, y2, color) {
      ctx.beginPath();
      ctx.moveTo(x1, y1);
      ctx.lineTo(x2, y2);
      ctx.strokeStyle = color;
      ctx.lineWidth = 1;
      ctx.stroke();
    }
    function dot(px, py, r, color) {
      ctx.beginPath();
      ctx.arc(px, py, r, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();
    }
    function curve(start, end, color) {
      ctx.beginPath();
      ctx.moveTo(x(start), start === 0 ? y(el[0]) : horizon);
      for (let m = Math.ceil(start); m < end; m += 4) ctx.lineTo(x(m), y(el[m]));
      ctx.lineTo(x(end), end === 1439 ? y(el[1439]) : horizon);
      ctx.lineWidth = 2.2;
      ctx.strokeStyle = color;
      ctx.stroke();
    }

    ctx.save();
    ctx.setTransform(width / w, 0, 0, height / h, 0, 0);
    ctx.textBaseline = 'middle';
    ctx.fillStyle = ink;
    ctx.fillRect(0, 0, w, h);
    dot(11, 13, 3.5, mint);
    label(clock(minute) + '  ' + angle, 22, 13, mint, 'left', 'bold 14px ' + mono);
    label(phase + (w >= 380 ? '  ·  UTC+05' : ''), w - 9, 13,
      altitude >= 0 ? amber : night, 'right', '600 13px "Segoe UI", sans-serif');

    ctx.fillStyle = '#112333';
    ctx.fillRect(left, top, right - left, bottom - top);
    ctx.fillStyle = '#29302e';
    ctx.fillRect(x(rise), top, x(set) - x(rise), bottom - top);
    for (let hour = 0; hour <= 24; hour += w < 475 ? 6 : 3) {
      const px = x(hour * 60);
      line(px, top, px, bottom, '#324651');
      label(pad(hour), px, 121, pale);
    }
    for (let a = min; a <= max; a += 20) {
      line(left, y(a), right, y(a), a ? '#324651' : '#9eb6bc');
      label(a + '°', left - 7, y(a), a ? pale : '#f0f4ef', 'right');
    }

    ctx.lineJoin = 'round';
    curve(0, rise, night);
    curve(rise, set, amber);
    curve(set, 1439, night);
    for (const t of [rise, noon, set]) {
      const py = t === noon ? y(el[noon]) : horizon;
      dot(x(t), py, 4.2, ink);
      dot(x(t), py, 2.8, amber);
    }
    line(probe, top - 3, probe, bottom + 3, mint);
    dot(probe, y(altitude), 6, ink);
    dot(probe, y(altitude), 4, mint);

    line(7, 134, w - 7, 134, '#324651');
    const font = (w < 340 ? '12px ' : '13px ') + mono;
    label('Rise ' + clock(rise), 8, 149, amber, 'left', font);
    label('Noon ' + clock(noon), w / 2, 149, amber, 'center', font);
    label('Set ' + clock(set), w - 8, 149, amber, 'right', font);
    ctx.restore();

    canvas.setAttribute?.('role', 'img');
    canvas.setAttribute?.('aria-label',
      'Sun elevation at ' + clock(minute) + ' in Tavda (UTC+05) is ' + angle + '. ' + phase +
      '. Geometric horizon crossings at ' + clock(rise) + ' and ' + clock(set) +
      '. Solar noon at ' + clock(noon) + ', ' + el[noon].toFixed(1) + '°.');
  };
})();
