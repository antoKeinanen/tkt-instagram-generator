([safe, minFont]) => {
  const problems = [];
  let smallest = Infinity;
  for (const el of document.querySelectorAll('[data-text]')) {
    if (!el.textContent.trim()) continue;
    const name = el.dataset.text;
    const r = el.getBoundingClientRect();
    const size = parseFloat(getComputedStyle(el).fontSize);
    smallest = Math.min(smallest, size);
    if (size < minFont - 0.5) problems.push(`${name}: font ${size}px below ${minFont}px`);
    if (r.left < safe.left - 1 || r.top < safe.top - 1 || r.right > safe.right + 1 || r.bottom > safe.bottom + 1)
      problems.push(`${name}: outside safe area`);
    if (el.scrollWidth > el.clientWidth + 1) problems.push(`${name}: overflows horizontally`);
  }
  if (!window.__storygen.fits) problems.push('content does not fit its area');
  return { ok: problems.length === 0, problems, scale: window.__storygen.scale, min_font_px: smallest };
}
