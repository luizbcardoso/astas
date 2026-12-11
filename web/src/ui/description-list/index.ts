import { cva, type VariantProps } from "class-variance-authority";

export { default as DescriptionList } from "./DescriptionList.vue";
export { default as DescriptionItem } from "./DescriptionItem.vue";
export { default as DescriptionTerm } from "./DescriptionTerm.vue";
export { default as DescriptionDetails } from "./DescriptionDetails.vue";

export const descriptionListVariants = cva("group/description w-full", {
  variants: {
    layout: {
      stacked: "flex flex-col divide-y divide-border",
      horizontal: "flex flex-col divide-y divide-border",
      grid: "grid gap-x-8 sm:grid-cols-2 [&>*]:border-t [&>*]:border-border",
    },
  },
  defaultVariants: {
    layout: "horizontal",
  },
});

export type DescriptionListVariants = VariantProps<
  typeof descriptionListVariants
>;
