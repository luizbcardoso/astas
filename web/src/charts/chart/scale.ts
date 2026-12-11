function niceStep(raw: number) {
  const mag = 10 ** Math.floor(Math.log10(raw));
  const norm = raw / mag;
  const nice = norm <= 1 ? 1 : norm <= 2 ? 2 : norm <= 5 ? 5 : 10;
  return nice * mag;
}

export function niceScale(values: number[], tickCount = 5) {
  const lo = Math.min(0, ...values);
  const hi = Math.max(...values);
  if (lo === hi)
    return { ticks: [lo], domain: [lo, lo + 1] as [number, number] };
  const step = niceStep((hi - lo) / tickCount);
  const ticks: number[] = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) {
    ticks.push(Number(v.toFixed(6)));
  }
  return { ticks, domain: [lo, hi] as [number, number] };
}

export function niceExtent(values: number[], tickCount = 5) {
  const lo = Math.min(...values);
  const hi = Math.max(...values);
  if (!values.length || lo === hi)
    return niceScale(values.length ? [lo] : [0], tickCount);
  const step = niceStep((hi - lo) / tickCount);
  const start = Math.floor(lo / step) * step;
  const end = Math.ceil(hi / step) * step;
  const ticks: number[] = [];
  for (let v = start; v <= end + 1e-9; v += step) {
    ticks.push(Number(v.toFixed(6)));
  }
  return { ticks, domain: [start, end] as [number, number] };
}
