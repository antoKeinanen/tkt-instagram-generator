// Shrinks (or grows, up to data-max-scale) the --s CSS variable until every
// [data-fit-box] fits without overflow. Sets window.__storygen when done.
(async () => {
  await document.fonts.ready;
  const root = document.documentElement;
  const boxes = [...document.querySelectorAll('[data-fit-box]')];
  const fits = () => boxes.every(b => b.scrollHeight <= b.clientHeight + 1 && b.scrollWidth <= b.clientWidth + 1);
  const set = s => root.style.setProperty('--s', s.toFixed(4));
  const max = parseFloat(root.dataset.maxScale || '1');
  let scale = max; set(max);
  if (!fits()) {
    let lo = 0.3, hi = max;
    for (let i = 0; i < 16; i++) { const mid = (lo + hi) / 2; set(mid); if (fits()) lo = mid; else hi = mid; }
    scale = lo; set(lo);
  }
  window.__storygen = { scale, fits: fits() };
})();
