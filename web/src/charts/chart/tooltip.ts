export interface ChartTooltipRow {
  label: string;
  value: string;
  color?: string;
  meta?: string;
}

const escape = (value: unknown) =>
  String(value).replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);

const muted = "color:var(--color-muted-foreground)";

export function chartTooltip(rows: ChartTooltipRow[], title?: string) {
  const body = rows
    .map(
      (row) =>
        `<div style="display:flex;align-items:center;gap:6px">` +
        (row.color
          ? `<span style="width:8px;height:8px;flex-shrink:0;border-radius:9999px;background:${row.color}"></span>`
          : "") +
        `<span style="${muted}">${escape(row.label)}</span>` +
        `<span style="margin-left:auto;padding-left:12px;font-weight:600;font-variant-numeric:tabular-nums">${escape(row.value)}</span>` +
        (row.meta
          ? `<span style="${muted};font-variant-numeric:tabular-nums">${escape(row.meta)}</span>`
          : "") +
        `</div>`,
    )
    .join("");
  const head = title
    ? `<div style="font-weight:600;margin-bottom:4px">${escape(title)}</div>`
    : "";
  return `<div style="font-size:0.8125rem;line-height:1.4">${head}<div style="display:flex;flex-direction:column;gap:4px">${body}</div></div>`;
}
