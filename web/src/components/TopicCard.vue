<script setup lang="ts">
import type { Area, Label } from "@/api";
import { AREA_VAR } from "@/areas";
import TopicTag from "@/components/TopicTag.vue";
import { Sparkline } from "@/charts/sparkline";
import { useDashboard } from "@/composables/useDashboard";
import { Card } from "@/ui/card";

/** A topic as a Card (the code in large type, the label, the size and a Sparkline with values written). */
const props = defineProps<{
  topic: { code: string; label: Label; area?: Area | null; works: number; periods: { share: number }[] };
  showArea?: boolean;
}>();
const { t, percent } = useDashboard();
const span = () => `${percent(props.topic.periods[0].share)} → ${percent(props.topic.periods[props.topic.periods.length - 1].share)}`;
</script>

<template>
  <Card class="flex h-full flex-col gap-2 p-5">
    <p class="flex items-center gap-2 text-heading-5 font-semibold tabular-nums tablet:text-heading-4">
      <span v-if="topic.area" aria-hidden="true" class="size-2.5 shrink-0 rounded-full" :style="{ backgroundColor: AREA_VAR[topic.area] }" />
      {{ topic.code }}
    </p>
    <TopicTag :code="topic.code" :label="topic.label" hide-code underline size="md" />
    <p class="text-body-sm text-muted-foreground">
      {{ t("topics.size", topic.works) }}<template v-if="showArea && topic.area"> · {{ t(`areas.${topic.area}`) }}</template>
    </p>
    <div class="mt-auto flex flex-wrap items-end justify-between gap-x-4 gap-y-2 pt-2">
      <Sparkline :data="topic.periods.map((p) => p.share)" :height="36" intent="neutral" class="w-28" :label="t('topics.shareLabel', { code: topic.code, values: span() })" />
      <p class="text-right text-body-sm tabular-nums">
        <span class="whitespace-nowrap">{{ span() }}</span>
      </p>
    </div>
  </Card>
</template>
