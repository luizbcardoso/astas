<script setup lang="ts">
import { computed, onBeforeUnmount, ref, useTemplateRef, watch } from "vue";
import type { TopicSummary } from "@/api";
import { AREA_ICON, AREA_VAR, landOf } from "@/areas";
import { pack } from "@/bubbles";
import { useDashboard } from "@/composables/useDashboard";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { contour } from "@/contour";

const props = defineProps<{ topics: TopicSummary[]; preview?: boolean }>();
const { t, to, text } = useDashboard();
const isPhone = useMediaQuery("(max-width: 767.98px)");
const byArea = computed(() => [...new Set(props.topics.map((topic) => topic.area))].map((area) => ({
  key: area ?? "none", icon: area && AREA_ICON[area], color: area ? AREA_VAR[area] : undefined, topics: props.topics.filter((topic) => topic.area === area),
})));

const PREVIEW_WIDTH = 1200;
const root = useTemplateRef<HTMLElement>("root");
const width = ref(props.preview ? PREVIEW_WIDTH : 0);
const observer = new ResizeObserver(([entry]) => { width.value = Math.round(entry.contentRect.width); });
watch(root, (element) => {
  observer.disconnect();
  if (element) observer.observe(element);
});
onBeforeUnmount(() => observer.disconnect());

const LETTER = 12.5;
const LARGEST = 1.45;
const SPACE = { near: 5, apart: 40, edge: 12 };
const bubbles = computed(() => {
  if (!width.value) return { height: 0, topics: [] };
  const ordered = byArea.value.flatMap((area) => [...area.topics].sort((a, b) => b.works - a.works));
  const longest = Math.max(...ordered.map((topic) => text(topic.label).text.length));
  const least = Math.max(Math.sqrt(longest * LETTER * LETTER * 0.43 + 900), 62);
  const roots = ordered.map((topic) => Math.sqrt(topic.works));
  const [low, high] = [Math.min(...roots), Math.max(...roots)];
  const items = ordered.map((topic, index) => ({
    topic, group: topic.area ?? "none", color: topic.area ? AREA_VAR[topic.area] : "var(--muted-foreground)",
    radius: least * (1 + ((LARGEST - 1) * (roots[index] - low)) / (high - low || 1)),
  }));
  const { places, height } = pack(items, width.value, SPACE);
  return { height, topics: places.map((place) => ({ ...place, font: LETTER * Math.sqrt(place.radius / least) })) };
});

const SHORE = 11;
const BEND = 56;
const lands = computed(() => [...new Set(bubbles.value.topics.map((topic) => topic.color))].map((color) => ({
  color, path: contour(bubbles.value.topics.filter((topic) => topic.color === color), SHORE, BEND),
})));
</script>

<template>
  <svg v-if="preview" aria-hidden="true" :viewBox="`0 0 ${width} ${bubbles.height}`" class="block w-full">
    <path v-for="area in lands" :key="area.color" :d="area.path" :fill="landOf(area.color)" class="opacity-25" />
    <circle v-for="item in bubbles.topics" :key="item.topic.code" :cx="item.x" :cy="item.y" :r="item.radius" :fill="landOf(item.color)" class="opacity-50" />
  </svg>

  <div v-else-if="!isPhone" ref="root" class="relative" :style="{ height: `${bubbles.height}px` }">
    <svg aria-hidden="true" class="absolute inset-0 size-full overflow-visible">
      <path v-for="area in lands" :key="area.color" :d="area.path" :fill="landOf(area.color)" class="opacity-25" />
    </svg>
    <ul>
      <li v-for="item in bubbles.topics" :key="item.topic.code">
        <RouterLink
          :to="to('topic', { code: item.topic.code })"
          class="group absolute flex -translate-1/2 flex-col items-center justify-center rounded-full text-center outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
          :style="{ left: `${item.x}px`, top: `${item.y}px`, width: `${2 * item.radius}px`, height: `${2 * item.radius}px`, fontSize: `${item.font}px` }"
        >
          <span aria-hidden="true" class="absolute inset-0 rounded-full opacity-50 transition-opacity duration-75 group-hover:opacity-75" :style="{ backgroundColor: landOf(item.color) }" />
          <span class="relative w-[78%] leading-tight font-semibold text-balance" :lang="text(item.topic.label).lang">{{ text(item.topic.label).text }}</span>
          <span class="relative mt-[0.35em] text-[0.9em] text-foreground/85 tabular-nums">{{ t("topics.size", item.topic.works) }}</span>
        </RouterLink>
      </li>
    </ul>
  </div>

  <div v-else class="flex flex-col gap-6">
    <section v-for="area in byArea" :key="area.key">
      <h2 class="flex items-center gap-2 text-body-md font-semibold">
        <component :is="area.icon" v-if="area.icon" aria-hidden="true" class="size-5" :style="{ color: area.color }" />{{ t(`areas.${area.key}`) }}
      </h2>
      <ul class="mt-1 divide-y divide-border">
        <li v-for="topic in area.topics" :key="topic.code">
          <RouterLink :to="to('topic', { code: topic.code })" class="flex justify-between gap-4 rounded-sm py-3 text-body-sm outline-none focus-visible:ring-2 focus-visible:ring-ring">
            <span :lang="text(topic.label).lang">{{ text(topic.label).text }}</span>
            <span class="shrink-0 text-muted-foreground tabular-nums">{{ t("topics.size", topic.works) }}</span>
          </RouterLink>
        </li>
      </ul>
    </section>
  </div>
</template>
