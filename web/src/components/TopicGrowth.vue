<script setup lang="ts">
import { ArrowDown, ArrowUp, Equal } from "@lucide/vue";
import { computed } from "vue";
import type { TopicSummary, World } from "@/api";
import { AREA_ICON, AREA_VAR } from "@/areas";
import OriginBadge from "@/components/OriginBadge.vue";
import WorldSummary from "@/components/WorldSummary.vue";
import { useDashboard } from "@/composables/useDashboard";
import { TREND_COLUMNS, useTrend } from "@/composables/useTrend";

const props = defineProps<{ topics: World["topics"]; named: Record<string, TopicSummary> }>();
const { t, to, text, language } = useDashboard();
const { ratio, columnName } = useTrend();

const grows = (value: number | null) => value !== null && value >= 1.1;
const falls = (value: number) => value <= 0.9;
const rows = computed(() => props.topics.map((topic) => {
  const [program, world, brazil] = TREND_COLUMNS.map((key) => ratio(topic.trend, key));
  const key = program === null || world === null ? "unknown" : grows(program) ? (grows(world) ? "both" : "here") : grows(world) ? "there" : "neither";
  return { code: topic.code, name: props.named[topic.code], change: { program, world, brazil }, key };
}));
const groups = computed(() => ["both", "here", "there", "neither", "unknown"].map((key) => {
  const first = key === "there" ? "world" : "program";
  return { key, rows: rows.value.filter((row) => row.key === key).sort((a, b) => (b.change[first] ?? 0) - (a.change[first] ?? 0)) };
}).filter((group) => group.rows.length));
const compared = computed(() => groups.value.filter((group) => group.key !== "unknown"));

function inWords(value: number | null) {
  if (value === null) return t("world.noData");
  const percent = Math.abs(value - 1).toLocaleString(language.value, { style: "percent", maximumFractionDigits: 0 });
  if (value >= 2) return t("world.grewTimes", { n: value.toLocaleString(language.value, { maximumFractionDigits: 1 }) });
  return grows(value) ? t("world.grew", { n: percent }) : falls(value) ? t("world.fell", { n: percent }) : t("world.same");
}

const COLUMNS = "grid gap-x-4 gap-y-3 tablet:grid-cols-[minmax(0,1fr)_repeat(3,10.5rem)]";
</script>

<template>
  <div class="flex flex-col gap-12">
    <WorldSummary v-if="compared.length" :groups="compared" />
    <section v-for="group in groups" :key="group.key" :aria-labelledby="`ritmo-${group.key}`">
      <div :class="COLUMNS" class="items-end px-3 pb-3">
        <h3 :id="`ritmo-${group.key}`" class="scroll-mt-24 text-body-lg font-semibold">
          {{ t(`world.${group.key}`) }} <span class="ml-1 font-normal text-muted-foreground tabular-nums">{{ group.rows.length }}</span>
        </h3>
        <p v-for="key in TREND_COLUMNS" :key="key" aria-hidden="true" class="hidden items-center gap-2 text-body-sm font-medium tablet:flex"><OriginBadge :origin="key" />{{ columnName(key) }}</p>
      </div>
      <ul class="border-t border-border">
        <li v-for="row in group.rows" :key="row.code" class="border-b border-border last:border-b-0">
          <div :class="COLUMNS" class="relative my-1.5 items-center rounded-lg p-3 transition-colors duration-75 hover:bg-foreground/[0.07]">
            <RouterLink
              :to="to('topic', { code: row.code })"
              class="flex items-start gap-2 text-body-md text-foreground outline-none after:absolute after:inset-0 after:rounded-lg hover:text-primary-text focus-visible:after:ring-2 focus-visible:after:ring-ring"
            >
              <component :is="AREA_ICON[row.name.area]" v-if="row.name?.area" aria-hidden="true" class="mt-[0.5lh] size-4 shrink-0 -translate-y-1/2" :style="{ color: AREA_VAR[row.name.area] }" />
              <span v-if="row.name?.label" class="min-w-0 font-medium" :lang="text(row.name.label).lang">{{ text(row.name.label).text }}</span>
              <span v-else class="font-medium">{{ row.code }}</span>
            </RouterLink>
            <dl class="flex flex-col gap-2 text-body-md tablet:contents">
              <div v-for="key in TREND_COLUMNS" :key="key" class="flex items-center gap-2">
                <dt class="flex w-28 items-center gap-2 text-muted-foreground tablet:sr-only"><OriginBadge :origin="key" />{{ columnName(key) }}</dt>
                <dd class="flex items-center gap-1.5 whitespace-nowrap" :class="key === 'program' ? 'font-semibold' : row.change[key] === null && 'text-muted-foreground'">
                  <component
                    :is="grows(row.change[key]) ? ArrowUp : falls(row.change[key]!) ? ArrowDown : Equal" v-if="row.change[key] !== null" aria-hidden="true" class="size-4 shrink-0"
                    :class="grows(row.change[key]) ? 'text-primary-text' : 'text-muted-foreground'"
                  />{{ inWords(row.change[key]) }}
                </dd>
              </div>
            </dl>
          </div>
        </li>
      </ul>
    </section>
  </div>
</template>
