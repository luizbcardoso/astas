<script setup lang="ts">
import { computed, onBeforeUnmount, ref, useTemplateRef, watch } from "vue";
import type { MapPoint, TopicSummary } from "@/api";
import { AREA_ICON, AREA_VAR } from "@/areas";
import { box, circle, contour, fill, join, meet, once, type Field } from "@/contour";
import { gather } from "@/gather";
import { overlapping, separate, snap, startOf } from "@/mapLayout";
import { useDashboard } from "@/composables/useDashboard";
import { useMediaQuery } from "@/composables/useMediaQuery";

const props = defineProps<{ points: MapPoint[]; topics: TopicSummary[]; preview?: boolean }>();
const { t, to, text } = useDashboard();
const pointed = ref("");
const isPhone = useMediaQuery("(max-width: 767.98px)");
const byArea = computed(() => [...new Set(props.topics.map((topic) => topic.area))].map((area) => ({
  key: area ?? "none", icon: area && AREA_ICON[area], color: area ? AREA_VAR[area] : undefined, topics: props.topics.filter((topic) => topic.area === area),
})));

const root = useTemplateRef<HTMLElement>("root");
const PREVIEW = { width: 900, height: 600 };
const size = ref(props.preview ? PREVIEW : { width: 0, height: 0 });
const observer = new ResizeObserver(([entry]) => { size.value = { width: Math.round(entry.contentRect.width), height: Math.round(entry.contentRect.height) }; });
watch(root, (element) => {
  observer.disconnect();
  if (element) observer.observe(element);
});
onBeforeUnmount(() => observer.disconnect());

const MOST_GROW = 1.25;
const sizes = (width: number, grow: number) => {
  const { name, font, land } = width >= 1200 ? { name: [228, 108], font: 16, land: 30 }
    : width >= 900 ? { name: [194, 104], font: 14, land: 24 } : { name: [160, 124], font: 14, land: 18 };
  return { grow, name: name.map((side) => side * grow), font: font * grow, land: land * grow, dot: 3 * grow, apart: 10 * grow, band: 28 * grow ** 2 };
};
const scale = computed(() => {
  if (props.preview) return { grow: 1, name: [84, 44], font: 0, land: 32, dot: 4.5, apart: 14, band: 34 };
  const { width, height } = size.value;
  return sizes(width, width >= 900 ? Math.min(Math.max(Math.sqrt(height / 704), 1), MOST_GROW) : 1);
});
const GAP = 8;
/** The height the names need: rows of names (as many per row as the width holds), each at the largest size the map
 * can grow to, so a program with many topics gets a taller map instead of names on top of each other. It depends on
 * the width only: sizing it by the current scale would feed back into the height that sets the scale. */
const needed = computed(() => {
  const { width } = size.value;
  if (!width || props.preview) return 0;
  const { name: [wide, tall], land, band } = sizes(width, width >= 900 ? MOST_GROW : 1);
  const [left, top] = [wide / 2 + land + 10, tall / 2 + band + land];
  const perRow = Math.max(Math.floor((width - 2 * left) / (wide + GAP)) + 1, 1);
  const rows = Math.ceil(props.topics.length / perRow);
  return Math.ceil((rows - 1) * (tall + 2 * band + 10) + 2 * top);
});
const clamp = (value: number, limit: number) => Math.min(Math.max(value, -limit), limit);

function spread(dots: { id: number; x: number; y: number }[], wide: number, tall: number) {
  const { apart, band } = scale.value;
  for (let round = 0; round < 200; round++) {
    dots.forEach((a, i) => dots.slice(i + 1).forEach((b) => {
      const [dx, dy] = [b.x - a.x || 0.1, b.y - a.y];
      const distance = Math.hypot(dx, dy);
      if (distance >= apart) return;
      const push = (apart - distance) / distance / 2;
      a.x -= dx * push;
      a.y -= dy * push;
      b.x += dx * push;
      b.y += dy * push;
    }));
    for (const dot of dots) {
      dot.x = clamp(dot.x, wide / 2 + 14);
      dot.y = clamp(dot.y, tall / 2 + band);
      if (Math.abs(dot.x) < wide / 2 + 6 && Math.abs(dot.y) < tall / 2 + 5) dot.y = (dot.y < 0 ? -1 : 1) * (tall / 2 + 5);
    }
  }
  return dots;
}

const names = computed(() => {
  const { width, height } = size.value;
  if (!width) return [];
  const { name: [wide, tall], land, band } = scale.value;
  const [left, top] = [wide / 2 + land + 10, tall / 2 + band + land];
  const placed = props.topics.map((topic, index) => {
    const points = props.points.filter((point) => point.code === topic.code);
    const { x, y } = startOf(points.map((point) => point.x), points.map((point) => point.y), index, props.topics.length);
    return { ...topic, color: topic.area ? AREA_VAR[topic.area] : "var(--muted-foreground)", points, from: { x, y }, x: left + x * (width - 2 * left), y: top + (1 - y) * (height - 2 * top) };
  });
  for (let round = 0; round < 1000; round++) {
    if (round === 500) {
      const tilt = wide / tall;
      gather(placed.map(({ x, y }) => ({ x, y: y * tilt })), placed.map((name) => name.area)).forEach((place, index) => Object.assign(placed[index], { x: place.x, y: place.y / tilt }));
    }
    if (round < 700) for (const name of placed) {
      name.x += (width / 2 - name.x) * 0.012;
      name.y += (height / 2 - name.y) * 0.02;
    }
    placed.forEach((a, i) => placed.slice(i + 1).forEach((b) => {
      const apart = a.area === b.area ? 0 : GAP + 10;
      const [needX, needY] = [wide + land + apart, tall + 2 * band + 10 + apart];
      const [x, y] = [(b.x - a.x) / needX || 0.01, (b.y - a.y) / needY || 0.01];
      const distance = (x ** 4 + y ** 4) ** 0.25;
      if (distance >= 1) return;
      const push = (1 - distance) / distance / 5;
      a.x -= x * push * needX;
      b.x += x * push * needX;
      a.y -= y * push * needY;
      b.y += y * push * needY;
    }));
    for (const name of placed) {
      name.x = Math.min(Math.max(name.x, left), width - left);
      name.y = Math.min(Math.max(name.y, top), height - top);
    }
  }
  const [boxWide, boxTall, bounds] = [wide + GAP, tall + 2 * band + 10, { left, right: width - left, top, bottom: height - top }];
  separate(placed, boxWide, boxTall, bounds);
  if (overlapping(placed, boxWide, boxTall)) snap(placed, boxWide, boxTall, bounds);
  return placed.map((name) => ({
    ...name,
    dots: spread(name.points.map((point) => {
      const x = clamp((point.x - name.from.x) * width * 0.9, wide / 2 + 12);
      const y = clamp((name.from.y - point.y) * height * 0.9, tall / 2 + band);
      const under = Math.abs(x) < wide / 2 + 6 && Math.abs(y) < tall / 2 + 5;
      return { id: point.id, x, y: under ? (y < 0 ? -1 : 1) * (tall / 2 + 5 + (Math.abs(y) / (tall / 2)) * (band - 6)) : y };
    }), wide, tall).map((dot) => ({ id: dot.id, x: name.x + dot.x, y: name.y + dot.y })),
  }));
});
const MARGIN = 64;
const SOFT = 9;
const AWAY = 200;
const COAST = 52;
const BORDER = 16;
const CORNER = 7;
const FAR = 24;
const ICON = 168;
const landOf = (name: (typeof names.value)[number]) => {
  const { name: [wide, tall], land, band } = scale.value;
  const middle = box(name.x + MARGIN, name.y + MARGIN, wide / 2 + 14, tall / 2 + band, 48);
  const whole = join([
    middle,
    ...name.dots.map((dot) => circle(dot.x + MARGIN, dot.y + MARGIN, land - SOFT)),
  ], SOFT);
  return (x: number, y: number) => (middle(x, y) > AWAY ? middle(x, y) : whole(x, y));
};
const draw = (field: Field) => contour(field, size.value.width + 2 * MARGIN, size.value.height + 2 * MARGIN);
const areas = computed(() => {
  const lands = names.value.map((name) => ({ name, field: once(landOf(name)) }));
  const coast = once(fill(once(join(lands.map((land) => land.field), COAST)), size.value.width + 2 * MARGIN, size.value.height + 2 * MARGIN));
  const all = [...new Set(names.value.map((name) => name.color))].map((color) => {
    const own = lands.filter((land) => land.name.color === color);
    return { color, own, near: once(join(own.map((land) => land.field), BORDER)) };
  });
  return all.map(({ color, own, near }) => {
    const others = all.filter((other) => other.color !== color);
    const field = once(meet([coast, ...others.map((other): Field => (x, y) => (near(x, y) - other.near(x, y)) / 2 + GAP / 2)], CORNER));
    const [x, y] = (["x", "y"] as const).map((axis) => own.reduce((sum, { name }) => sum + name[axis], 0) / own.length);
    const heart = own.map(({ name }) => name).reduce((best, name) => (Math.hypot(name.x - x, name.y - y) < Math.hypot(best.x - x, best.y - y) ? name : best));
    return {
      color, heart, icon: heart.area && AREA_ICON[heart.area], land: color.replace("--area-", "--land-"), path: draw(field),
      topics: own.map((land) => ({
        code: land.name.code,
        path: draw((px, py) => {
          const inArea = field(px, py);
          return inArea > FAR ? inArea : own.reduce((most, other) => (other === land ? most : Math.max(most, (land.field(px, py) - other.field(px, py)) / 2)), inArea);
        }),
      })),
    };
  });
});
</script>

<template>
  <svg v-if="preview" aria-hidden="true" :viewBox="`0 0 ${PREVIEW.width} ${PREVIEW.height}`" class="block w-full">
    <g :transform="`translate(${-MARGIN} ${-MARGIN})`">
      <path v-for="area in areas" :key="area.color" :d="area.path" :fill="area.land" class="opacity-30 dark:opacity-28" />
    </g>
    <template v-for="name in names" :key="name.code">
      <circle v-for="dot in name.dots" :key="dot.id" :cx="dot.x" :cy="dot.y" :r="scale.dot" :fill="name.color" />
    </template>
  </svg>

  <div v-else-if="!isPhone" ref="root" class="relative h-[58rem] desktop:h-[clamp(44rem,100svh-23rem,62rem)]" :style="{ minHeight: `${needed}px` }">
    <svg aria-hidden="true" class="absolute inset-0 size-full overflow-visible">
      <g :transform="`translate(${-MARGIN} ${-MARGIN})`">
        <path v-for="area in areas" :key="area.color" :d="area.path" :fill="area.land" class="opacity-30 dark:opacity-28" />
        <template v-for="area in areas" :key="area.color">
          <path v-for="topic in area.topics" :key="topic.code" :d="topic.path" :fill="area.land" class="transition-opacity duration-75" :class="topic.code === pointed ? 'opacity-30' : 'opacity-0'" />
        </template>
      </g>
      <component
        :is="area.icon" v-for="area in areas.filter((item) => item.icon)" :key="area.color" :x="area.heart.x - ICON / 2" :y="area.heart.y - ICON / 2" :width="ICON" :height="ICON"
        :stroke="area.land" stroke-width="1" class="opacity-10"
      />
      <template v-for="name in names" :key="name.code">
        <circle v-for="dot in name.dots" :key="dot.id" :cx="dot.x" :cy="dot.y" :r="name.code === pointed ? scale.dot + 1 : scale.dot" :fill="name.color" />
      </template>
    </svg>
    <ul>
      <li v-for="name in names" :key="name.code">
        <RouterLink
          :to="to('topic', { code: name.code })"
          class="absolute flex -translate-1/2 flex-col items-center justify-center rounded-3xl text-center outline-none focus-visible:ring-2 focus-visible:ring-ring"
          :style="{ left: `${name.x}px`, top: `${name.y}px`, width: `${scale.name[0]}px`, height: `${scale.name[1]}px` }"
          @mouseenter="pointed = name.code" @mouseleave="pointed = ''" @focus="pointed = name.code" @blur="pointed = ''"
        >
          <span class="leading-snug font-semibold text-balance" :style="{ fontSize: `${scale.font}px` }" :lang="text(name.label).lang">{{ text(name.label).text }}</span>
          <span class="mt-1 font-semibold text-foreground/80 tabular-nums" :style="{ fontSize: `${12 * scale.grow}px` }">{{ t("topics.size", name.works) }}</span>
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
