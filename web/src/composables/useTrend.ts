import type { TopicTrend } from "@/api";
import { useDashboard } from "@/composables/useDashboard";

export const TREND_COLUMNS = ["program", "world", "brazil"] as const;
export type TrendColumn = (typeof TREND_COLUMNS)[number];

/** World shares are tiny next to the program's, so each column is read by its own change from first to last period. */
export function useTrend() {
  const { t, language } = useDashboard();
  const share = (value: number | null) =>
    value === null ? "—" : (value * 100).toLocaleString(language.value, { minimumSignificantDigits: 2, maximumSignificantDigits: 2 }) + "%";
  const change = (periods: TopicTrend["periods"], key: TrendColumn) => {
    const first = periods[0]?.[key];
    const last = periods[periods.length - 1]?.[key];
    if (!first || last === null || last === undefined) return "—";
    const ratio = last / first;
    const word = ratio >= 1.1 ? t("topics.grows") : ratio <= 0.9 ? t("topics.falls") : t("topics.stable");
    return `${word} ${t("topics.times", { n: ratio.toLocaleString(language.value, { minimumFractionDigits: 1, maximumFractionDigits: 1 }) })}`;
  };
  const columnName = (key: TrendColumn) => t(`topics.trend${key[0].toUpperCase()}${key.slice(1)}`);
  return { share, change, columnName };
}
