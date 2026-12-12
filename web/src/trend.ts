type Value = number | null | undefined;
const present = (value: Value): value is number => typeof value === "number";

/** The change of a share between the first and the last period, for the trend views.
 * null: no data (a missing first or last value, or a share that is zero in every period). Infinity: the share was zero
 * in the first period and is not zero in the last (the topic appeared); a zero first share used to read as "no
 * data". 0 → 0 with a share in between is no change (1), not missing data. */
export function change(values: Value[]): number | null {
  const [first, last] = [values[0], values[values.length - 1]];
  if (!present(first) || !present(last)) return null;
  if (first > 0) return last / first;
  if (last > 0) return Infinity;
  return values.some((value) => present(value) && value > 0) ? 1 : null;
}

/** Each period's share relative to the first period with a share above zero (the line's base), so that a topic that
 * appeared later still gets a line; the zero periods before the base are drawn at zero. All null when the series has
 * no share above zero (nothing to draw). */
export function relative(values: Value[]): (number | null)[] {
  const base = values.find((value): value is number => present(value) && value > 0);
  if (base === undefined) return values.map(() => null);
  return values.map((value) => (present(value) ? value / base : null));
}

/** Whether a series has anything to draw: a share above zero in some period. A series of zeros (an OpenAlex series of
 * a topic without footprint) is left out of the chart, like a missing one. */
export const drawable = (values: Value[]) => values.some((value) => present(value) && value > 0);
