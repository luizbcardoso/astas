import { cva, type VariantProps } from "class-variance-authority";

export { default as Accordion } from "./Accordion.vue";
export { default as AccordionItem } from "./AccordionItem.vue";
export { default as AccordionTrigger } from "./AccordionTrigger.vue";
export { default as AccordionContent } from "./AccordionContent.vue";

export const accordionVariants = cva("", {
  variants: {
    variant: {
      default:
        "overflow-hidden rounded-xl border border-border divide-y divide-border",
      separated: "flex flex-col gap-3",
    },
  },
  defaultVariants: {
    variant: "default",
  },
});

export type AccordionVariants = VariantProps<typeof accordionVariants>;

export const accordionItemVariants = cva("", {
  variants: {
    variant: {
      default: "",
      separated: "overflow-hidden rounded-xl border border-border",
    },
  },
  defaultVariants: {
    variant: "default",
  },
});

export const accordionTriggerVariants = cva(
  "group flex flex-1 items-center justify-between gap-4 px-4 py-4 text-left text-action-md font-medium text-foreground outline-none cursor-pointer transition-colors hover:bg-muted/50 focus-visible:ring-2 focus-visible:ring-ring/50 focus-visible:ring-inset disabled:pointer-events-none disabled:opacity-50 [&>svg]:size-4 [&>svg]:shrink-0 [&>svg]:text-muted-foreground [&>svg]:transition-transform [&>svg]:duration-200 [&>svg]:ease-out-quart data-[state=open]:[&>svg]:rotate-180",
);
