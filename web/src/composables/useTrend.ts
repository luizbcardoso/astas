import type { TopicTrend } from "@/api";
import { useDashboard } from "@/composables/useDashboard";

export const TREND_COLUMNS = ["program", "world", "brazil"] as const;
export type TrendColumn = (typeof TREND_COLUMNS)[number];

export const grows = (value: number | null) => value !== null && value >= 1.1;
export const falls = (value: number | null) => value !== null && value <= 0.9;

export function useTrend() {
  const { t, language } = useDashboard();
  const share = (value: number) => (value * 100).toLocaleString(language.value, { minimumSignificantDigits: 2, maximumSignificantDigits: 2 }) + "%";
  const ratio = (periods: TopicTrend["periods"], key: TrendColumn) => {
    const first = periods[0]?.[key];
    const last = periods[periods.length - 1]?.[key];
    return !first || last === null || last === undefined ? null : last / first;
  };
  const inWords = (value: number | null) => {
    if (value === null) return t("world.noData");
    const percent = Math.abs(value - 1).toLocaleString(language.value, { style: "percent", maximumFractionDigits: 0 });
    if (value >= 2) return t("world.grewTimes", { n: value.toLocaleString(language.value, { maximumFractionDigits: 1 }) });
    return grows(value) ? t("world.grew", { n: percent }) : falls(value) ? t("world.fell", { n: percent }) : t("world.same");
  };
  const columnName = (key: TrendColumn) => t(`topics.trend${key[0].toUpperCase()}${key.slice(1)}`);
  return { share, ratio, inWords, columnName };
}
