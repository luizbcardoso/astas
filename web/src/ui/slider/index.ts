import { cva, type VariantProps } from "class-variance-authority";

export { default as Slider } from "./Slider.vue";

export function clampRangeThumb(
  base: number[],
  index: number,
  value: number,
  min: number,
  max: number,
  gap: number,
): number[] {
  const lower = index > 0 ? (base[index - 1] ?? min) + gap : min;
  const upper = index < base.length - 1 ? (base[index + 1] ?? max) - gap : max;
  const result = [...base];
  result[index] = Math.min(Math.max(value, lower), upper);
  return result;
}

export const sliderVariants = cva(
  "relative flex w-full touch-none select-none items-center data-[disabled]:pointer-events-none data-[disabled]:opacity-50 data-[orientation=vertical]:h-44 data-[orientation=vertical]:w-auto data-[orientation=vertical]:flex-col",
);

export const sliderTrackVariants = cva(
  "relative grow overflow-hidden rounded-full bg-input data-[orientation=horizontal]:w-full data-[orientation=vertical]:h-full",
  {
    variants: {
      size: {
        sm: "data-[orientation=horizontal]:h-1 data-[orientation=vertical]:w-1",
        md: "data-[orientation=horizontal]:h-1.5 data-[orientation=vertical]:w-1.5",
        lg: "data-[orientation=horizontal]:h-2 data-[orientation=vertical]:w-2",
      },
    },
    defaultVariants: {
      size: "md",
    },
  },
);

export type SliderVariants = VariantProps<typeof sliderTrackVariants>;

export const sliderThumbVariants = cva(
  "relative block shrink-0 cursor-grab rounded-full after:absolute after:-inset-1 after:rounded-full after:content-[''] border-2 border-primary-text bg-background shadow-s outline outline-2 outline-background transition-[box-shadow,transform] hover:z-10 hover:shadow-m focus-visible:z-10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/60 focus-visible:ring-offset-2 focus-visible:ring-offset-background active:z-10 active:scale-95 active:cursor-grabbing data-[disabled]:cursor-not-allowed",
  {
    variants: {
      size: {
        sm: "size-4",
        md: "size-5",
        lg: "size-6",
      },
    },
    defaultVariants: {
      size: "md",
    },
  },
);
