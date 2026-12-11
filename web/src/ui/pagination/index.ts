import { cva, type VariantProps } from "class-variance-authority";

export { PaginationRoot } from "reka-ui";

export { default as Pagination } from "./Pagination.vue";
export { default as PaginationList } from "./PaginationList.vue";
export { default as PaginationItem } from "./PaginationItem.vue";
export { default as PaginationEllipsis } from "./PaginationEllipsis.vue";
export { default as PaginationPrev } from "./PaginationPrev.vue";
export { default as PaginationNext } from "./PaginationNext.vue";
export { default as PaginationFirst } from "./PaginationFirst.vue";
export { default as PaginationLast } from "./PaginationLast.vue";

export const paginationItemVariants = cva(
  "inline-flex items-center justify-center gap-1.5 font-medium whitespace-nowrap outline-none transition-colors select-none [&_svg]:shrink-0",
  {
    variants: {
      size: {
        lg: "h-11 min-w-11 px-3.5 text-action-lg [&_svg]:size-5",
        md: "h-10 min-w-10 px-3 text-action-md [&_svg]:size-4",
        sm: "h-8 min-w-8 px-2.5 text-action-md [&_svg]:size-4",
        xs: "h-7 min-w-7 px-2 text-action-sm [&_svg]:size-3.5",
      },
      interactive: {
        true: "cursor-pointer text-foreground hover:bg-accent hover:text-accent-foreground focus-visible:relative focus-visible:z-10 focus-visible:ring-2 focus-visible:ring-ring/50 focus-visible:ring-inset focus-visible:outline-none disabled:pointer-events-none disabled:opacity-50 data-[selected]:text-primary-text data-[selected]:font-semibold",
        false: "text-muted-foreground",
      },
    },
    defaultVariants: {
      size: "md",
      interactive: true,
    },
  },
);

export type PaginationItemVariants = VariantProps<
  typeof paginationItemVariants
>;
