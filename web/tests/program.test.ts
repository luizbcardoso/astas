import { expect, test } from "vitest";
import { programArea } from "@/program";

test("every degree prefix of UFN's programs is dropped", () => {
  expect(programArea("Programa de Pós-Graduação em Nanociências")).toBe("Nanociências");
  expect(programArea("Mestrado em Ciências da Saúde e da Vida")).toBe("Ciências da Saúde e da Vida");
  expect(programArea("Mestrado Profissional em Saúde Materno Infantil")).toBe("Saúde Materno Infantil");
  expect(programArea("Professional Master Degree in Mother and Child Health")).toBe("Mother and Child Health");
  expect(programArea("Academic Master's in Humanities and Languages Teaching")).toBe("Humanities and Languages Teaching");
});
