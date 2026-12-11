import type { InjectionKey, Ref } from "vue";
import type { Program } from "@/api";

export const PROGRAM: InjectionKey<Ref<Program | undefined>> = Symbol("program");

/** The program's area without the degree words ("Programa de Pós-Graduação em …"): "Nanociências". */
export function programArea(name: string): string {
  return name.replace(/^(Programa de Pós-Graduação em|Mestrado Acadêmico em|Graduate Program in)\s+/i, "");
}
