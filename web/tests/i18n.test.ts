import { describe, expect, it } from "vitest";
import { localized } from "../src/i18n";

describe("localized", () => {
  it("uses the asked language, then Portuguese, then English with its own lang", () => {
    expect(localized({ pt: "Pele", en: "Skin" }, "en")).toEqual({ text: "Skin", lang: "en" });
    expect(localized({ en: "Skin" }, "en")).toEqual({ text: "Skin", lang: "en" });
    expect(localized({ pt: "Pele" }, "en")).toEqual({ text: "Pele", lang: "pt-BR" });
    expect(localized({ en: "Skin" }, "pt-BR")).toEqual({ text: "Skin", lang: "en" });
    expect(localized(null, "pt-BR")).toEqual({ text: "", lang: "pt-BR" });
  });
});
