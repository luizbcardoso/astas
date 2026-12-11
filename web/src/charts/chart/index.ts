import { cva, type VariantProps } from "class-variance-authority";

export { default as Chart } from "./Chart.vue";
export { default as ChartContainer } from "./ChartContainer.vue";
export {
  default as ChartLegend,
  type ChartLegendItem,
} from "./ChartLegend.vue";
export { default as ChartDataTable } from "./ChartDataTable.vue";
export { chartPalette, chartColor } from "./palette";
export { niceScale, niceExtent } from "./scale";
export { chartTooltip, type ChartTooltipRow } from "./tooltip";

export const chartVariants = cva(
  "flex flex-col rounded-xl border border-border bg-card text-card-foreground shadow-s [--chart-surface:var(--color-card)]",
  {
    variants: {
      size: {
        sm: "gap-2 p-4",
        md: "gap-2.5 p-5",
        lg: "gap-3 p-6",
      },
    },
    defaultVariants: {
      size: "md",
    },
  },
);

export type ChartVariants = VariantProps<typeof chartVariants>;
