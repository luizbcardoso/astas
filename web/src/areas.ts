import { Atom, HeartPulse, Leaf, Shapes, Users } from "@lucide/vue";
import type { Area } from "@/api";

export const AREA_VAR: Record<Area, string> = {
  physical_sciences: "var(--area-physical-sciences)",
  life_sciences: "var(--area-life-sciences)",
  health_sciences: "var(--area-health-sciences)",
  social_sciences: "var(--area-social-sciences)",
  multidisciplinary: "var(--area-multidisciplinary)",
};

export const landOf = (color: string) => color.replace("--area-", "--land-");

export const AREA_ICON = { physical_sciences: Atom, life_sciences: Leaf, health_sciences: HeartPulse, social_sciences: Users, multidisciplinary: Shapes };
