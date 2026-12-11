import { cva, type VariantProps } from "class-variance-authority";

export { default as Sparkline } from "./Sparkline.vue";

export const sparklineVariants = cva("block w-full overflow-visible", {
  variants: {
    intent: {
      primary: "text-primary",
      success: "text-success",
      warning: "text-warning",
      danger: "text-danger",
      neutral: "text-muted-foreground",
    },
  },
  defaultVariants: {
    intent: "primary",
  },
});

export type SparklineVariants = VariantProps<typeof sparklineVariants>;
