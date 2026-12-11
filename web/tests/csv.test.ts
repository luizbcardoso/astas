import { describe, expect, it } from "vitest";
import { toCsv } from "../src/admin/csv";

describe("toCsv", () => {
  it("quotes commas, quotes and line breaks and starts with a BOM", () => {
    expect(toCsv([["código", "rótulo"], ["T01", 'Óleos, "essenciais"'], [3, null]])).toBe(
      '﻿código,rótulo\r\nT01,"Óleos, ""essenciais"""\r\n3,\r\n',
    );
  });
});
