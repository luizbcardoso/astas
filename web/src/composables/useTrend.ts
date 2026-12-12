import type { TopicTrend } from "@/api";
import { useDashboard } from "@/composables/useDashboard";

export const TREND_COLUMNS = ["program", "world", "brazil"] as const;
export type TrendColumn = (typeof TREND_COLUMNS)[number];

export function useTrend() {
  const { t, language } = useDashboard();
  const share = (value: number | null) =>
    value === null ? "—" : (value * 100).toLocaleString(language.value, { minimumSignificantDigits: 2, maximumSignificantDigits: 2 }) + "%";
  const ratio = (periods: TopicTrend["periods"], key: TrendColumn) => {
    const first = periods[0]?.[key];
    const last = periods[periods.length - 1]?.[key];
    return !first || last === null || last === undefined ? null : last / first;
  };
  const change = (periods: TopicTrend["periods"], key: TrendColumn) => {
    const value = ratio(periods, key);
    if (value === null) return "—";
    const word = value >= 1.1 ? t("topics.grows") : value <= 0.9 ? t("topics.falls") : t("topics.stable");
    return `${word} ${t("topics.times", { n: value.toLocaleString(language.value, { minimumFractionDigits: 1, maximumFractionDigits: 1 }) })}`;
  };
  const columnName = (key: TrendColumn) => t(`topics.trend${key[0].toUpperCase()}${key.slice(1)}`);
  return { share, ratio, change, columnName };
}
