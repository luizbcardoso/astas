import type { Area } from "@/api";

/** Area colours from theme.css (config/palette.yaml), applied as inline styles since theme.css is not a Tailwind source. */
export const AREA_VAR: Record<Area, string> = {
  physical_sciences: "var(--area-physical-sciences)",
  life_sciences: "var(--area-life-sciences)",
  health_sciences: "var(--area-health-sciences)",
  social_sciences: "var(--area-social-sciences)",
  multidisciplinary: "var(--area-multidisciplinary)",
};
