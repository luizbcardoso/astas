/** The change of a share between the first and the last period, for the trend views.
 * null: no data (a missing value, or no share in any period). Infinity: the share was zero in the first period and
 * is not zero in the last (the topic appeared); a zero first share used to read as "no data". */
export function change(values: (number | null | undefined)[]): number | null {
  const [first, last] = [values[0], values[values.length - 1]];
  if (first === null || first === undefined || last === null || last === undefined) return null;
  if (first === 0) return last > 0 ? Infinity : null;
  return last / first;
}

/** Each period's share relative to the first period with a share above zero (the line's base), so that a topic that
 * appeared later still gets a line; null where the value is missing or before any base exists. */
export function relative(values: (number | null | undefined)[]): (number | null)[] {
  const base = values.find((value): value is number => typeof value === "number" && value > 0);
  if (base === undefined) return values.map(() => null);
  return values.map((value) => (value === null || value === undefined ? null : value / base));
}
