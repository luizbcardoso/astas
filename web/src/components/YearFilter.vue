<script setup lang="ts">
import { computed, onBeforeUnmount, ref, useTemplateRef, watch } from "vue";
import { useDashboard } from "@/composables/useDashboard";
import { Slider } from "@/ui/slider";

const props = defineProps<{ totals: { year: number; works: number }[]; found: Record<string, number>; from?: number; to?: number }>();
const emit = defineEmits<{ change: [from?: number, to?: number] }>();
const { t, number } = useDashboard();

const first = computed(() => props.totals[0].year);
const last = computed(() => props.totals[props.totals.length - 1].year);
const most = computed(() => Math.max(...props.totals.map((item) => item.works), 1));
const span = ref<number[]>([]);
watch(() => [props.from ?? first.value, props.to ?? last.value], (value) => (span.value = value), { immediate: true });
const inSpan = (year: number) => year >= span.value[0] && year <= span.value[1];

let wait: ReturnType<typeof setTimeout> | undefined;
onBeforeUnmount(() => clearTimeout(wait));
function choose(value: number[], pause = 0) {
  span.value = value.map(Math.round);
  clearTimeout(wait);
  wait = setTimeout(() => {
    const [from, to] = span.value;
    if (from === first.value && to === last.value) emit("change");
    else emit("change", from, to);
  }, pause);
}

const chart = useTemplateRef<HTMLElement>("chart");
let drag: { anchor: number; before: number[]; moved: boolean } | undefined;
function yearAt(event: PointerEvent) {
  const box = chart.value!.getBoundingClientRect();
  const index = Math.floor(((event.clientX - box.left) / box.width) * props.totals.length);
  return props.totals[Math.min(Math.max(index, 0), props.totals.length - 1)].year;
}
function start(event: PointerEvent, end: boolean) {
  if (event.button) return;
  const year = yearAt(event);
  const [from, to] = span.value;
  (event.currentTarget as HTMLElement).setPointerCapture(event.pointerId);
  drag = { anchor: !end || from === to ? (end ? from : year) : year - from < to - year ? to : from, before: span.value, moved: false };
  span.value = [drag.anchor, year].sort((a, b) => a - b);
}
function move(event: PointerEvent) {
  if (!drag) return;
  const year = yearAt(event);
  drag.moved ||= year !== drag.anchor;
  span.value = [drag.anchor, year].sort((a, b) => a - b);
}
function stop(end: boolean) {
  if (!drag) return;
  const { anchor, before, moved } = drag;
  drag = undefined;
  choose(!end && !moved && before[0] === anchor && before[1] === anchor ? [first.value, last.value] : span.value);
}
function cancel() {
  if (drag) span.value = drag.before;
  drag = undefined;
}
const edge = computed(() => `calc(${50 / props.totals.length}% - 0.5rem)`);
</script>

<template>
  <section aria-labelledby="por-ano">
    <div class="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
      <h2 id="por-ano" class="text-body-sm font-semibold">{{ t("works.byYear") }}</h2>
      <p class="text-body-sm text-muted-foreground">{{ t("works.yearHint") }}</p>
    </div>
    <div ref="chart" aria-hidden="true" class="mt-3 flex h-[5.25rem] cursor-pointer touch-pan-y items-stretch select-none" @pointerdown="start($event, false)" @pointermove="move" @pointerup="stop(false)" @pointercancel="cancel">
      <div v-for="item in totals" :key="item.year" class="group flex flex-1 flex-col justify-end px-px tablet:px-1">
        <span class="hidden text-center text-caption tabular-nums tablet:block" :class="inSpan(item.year) ? 'text-foreground' : 'text-muted-foreground/60'">{{ inSpan(item.year) && found[item.year] ? number(found[item.year]) : "" }}</span>
        <div class="relative overflow-hidden rounded-t-sm bg-foreground/10 transition-colors group-hover:bg-foreground/20" :style="{ height: `${(item.works / most) * 60}px` }">
          <div class="absolute inset-x-0 bottom-0 transition-[height,background-color] duration-200" :class="inSpan(item.year) ? 'bg-primary' : 'bg-foreground/15'" :style="{ height: `${((found[item.year] ?? 0) / Math.max(item.works, 1)) * 100}%` }" />
        </div>
      </div>
    </div>
    <div class="cursor-pointer touch-pan-y" :style="{ paddingInline: edge }" @pointerdown.capture.stop="start($event, true)" @pointermove="move" @pointerup="stop(true)" @pointercancel="cancel">
      <Slider
        :model-value="span" :min="first" :max="last" :min-steps-between-thumbs="0" size="sm" class="h-6 **:[[role=slider]]:scale-100! **:[[role=slider]]:border-primary" :thumb-labels="[t('works.yearFrom'), t('works.yearTo')]"
        @update:model-value="choose($event as number[], 350)"
      />
    </div>
    <div aria-hidden="true" class="flex text-caption tabular-nums">
      <span
        v-for="(item, index) in totals" :key="item.year" class="flex-1 text-center" :class="[inSpan(item.year) ? 'text-foreground' : 'text-muted-foreground', index % 6 && 'max-tablet:invisible max-tablet:w-0']"
      >{{ item.year }}</span>
    </div>
  </section>
</template>
