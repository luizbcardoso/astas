export const chartPalette = [
  "var(--color-primary)",
  "var(--chart-2)",
  "var(--chart-3)",
  "var(--chart-4)",
  "var(--chart-5)",
] as const;

export function chartColor(index: number): string {
  return chartPalette[index % chartPalette.length] ?? chartPalette[0];
}
