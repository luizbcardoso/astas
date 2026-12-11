/** FUSE's soft Alert turns into a solid block in dark mode; ASTAS keeps the soft tokens there too, through props. */
export const SOFT_DARK = {
  info: "dark:bg-info-soft dark:text-info-soft-foreground",
  warning: "dark:bg-warning-soft dark:text-warning-soft-foreground",
  danger: "dark:bg-danger-soft dark:text-danger-soft-foreground",
} as const;
