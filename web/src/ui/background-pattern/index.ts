import { cva, type VariantProps } from "class-variance-authority";

export { default as BackgroundPattern } from "./BackgroundPattern.vue";

export const backgroundPatternVariants = cva(
  "pointer-events-none text-border",
  {
    variants: {
      fade: {
        none: "",
        top: "[mask-image:linear-gradient(to_top,transparent,black)]",
        bottom: "[mask-image:linear-gradient(to_bottom,transparent,black)]",
        edges:
          "[mask-image:radial-gradient(ellipse_at_center,black,transparent_75%)]",
      },
    },
    defaultVariants: {
      fade: "none",
    },
  },
);

export type BackgroundPatternVariants = VariantProps<
  typeof backgroundPatternVariants
>;
