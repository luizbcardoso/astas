import type { Area } from "@/api";

/** OpenAlex domain names (English, as the API gives them) to the area keys the interface translates. */
export const DOMAIN_AREA: Record<string, Area> = {
  "Physical Sciences": "physical_sciences",
  "Life Sciences": "life_sciences",
  "Health Sciences": "health_sciences",
  "Social Sciences": "social_sciences",
};

/** The i18n key of an OpenAlex field: its 26 names are translated in the locale files; subfields and topics are not. */
export const fieldKey = (name: string) => `openalex.fields.${name.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "")}`;
