import { cva, type VariantProps } from "class-variance-authority";

export { default as Breadcrumb } from "./Breadcrumb.vue";
export { default as BreadcrumbList } from "./BreadcrumbList.vue";
export { default as BreadcrumbItem } from "./BreadcrumbItem.vue";
export { default as BreadcrumbLink } from "./BreadcrumbLink.vue";
export { default as BreadcrumbPage } from "./BreadcrumbPage.vue";
export { default as BreadcrumbSeparator } from "./BreadcrumbSeparator.vue";
export { default as BreadcrumbEllipsis } from "./BreadcrumbEllipsis.vue";

export const breadcrumbItemVariants = cva(
  "inline-flex items-center gap-1.5 [&_svg]:shrink-0",
  {
    variants: {
      size: {
        lg: "text-body-lg [&_svg]:size-5",
        md: "text-body-md [&_svg]:size-4",
        sm: "text-body-sm [&_svg]:size-3.5",
        xs: "text-caption [&_svg]:size-3",
      },
    },
    defaultVariants: {
      size: "md",
    },
  },
);

export type BreadcrumbItemVariants = VariantProps<
  typeof breadcrumbItemVariants
>;
