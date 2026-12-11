<script setup lang="ts">
import type { HTMLAttributes } from "vue";
import { Check, TrendingDown, TrendingUp } from "@lucide/vue";
import { cn } from "@/lib/utils";
import { Avatar } from "@/ui/avatar";
import { Badge } from "@/ui/badge";
import { Sparkline } from "@/charts/sparkline";
import type {
  ProductPreviewItem,
  ProductPreviewMetric,
  ProductPreviewNotification,
} from ".";
import { useFuseLocale } from "@/lib/locale";

interface Props {
  title?: string;
  period?: string;
  metrics?: ProductPreviewMetric[];
  series?: number[];
  notification?: ProductPreviewNotification | null;
  listTitle?: string;
  items?: ProductPreviewItem[];
  label?: string;
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  title: () => useFuseLocale().productPreview.title,
  period: () => useFuseLocale().productPreview.period,
  metrics: () => [
    { label: "Revenue", value: "$48.2k", delta: 12.4 },
    { label: "Active users", value: "3,194", delta: 8.1 },
    { label: "Conversion", value: "4.6%", delta: 0.8 },
  ],
  series: () => [12, 18, 15, 24, 22, 30, 27, 36, 33, 42, 39, 48],
  notification: () => ({
    title: "Payment received",
    description: "Invoice #1042 was paid",
  }),
  listTitle: () => useFuseLocale().productPreview.listTitle,
  items: () => [
    { name: "Northwind", detail: "Pro · 24 seats", value: "$2,480" },
    { name: "Globex", detail: "Team · 12 seats", value: "$1,320" },
    { name: "Initech", detail: "Team · 8 seats", value: "$880" },
  ],
  label: () => useFuseLocale().productPreview.label,
});

function initials(item: ProductPreviewItem) {
  return item.initials ?? item.name.slice(0, 2).toUpperCase();
}

function formatDelta(delta: number) {
  return `${delta > 0 ? "+" : ""}${delta}%`;
}
</script>

<template>
  <div
    role="img"
    :aria-label="label"
    :class="cn('@container relative isolate w-full', props.class)"
  >
    <div aria-hidden="true" class="relative @md:pt-6 @md:pr-8 @md:pb-24">
      <div
        class="overflow-hidden rounded-xl border border-border bg-card text-card-foreground shadow-l"
      >
        <div
          class="flex items-center justify-between gap-3 border-b border-border px-4 py-3"
        >
          <span class="truncate text-body-sm font-semibold">{{ title }}</span>
          <span class="shrink-0 text-caption text-muted-foreground">
            {{ period }}
          </span>
        </div>
        <dl class="grid grid-cols-2 gap-4 px-4 pt-4 @md:grid-cols-3">
          <div
            v-for="(metric, index) in metrics"
            :key="metric.label"
            :class="cn('min-w-0', index > 1 && 'hidden @md:block')"
          >
            <dt class="truncate text-caption text-muted-foreground">
              {{ metric.label }}
            </dt>
            <dd class="mt-1 flex flex-col items-start gap-1.5">
              <span class="text-heading-5 font-semibold tabular-nums">
                {{ metric.value }}
              </span>
              <Badge
                v-if="metric.delta !== undefined"
                variant="soft"
                :intent="metric.delta >= 0 ? 'success' : 'danger'"
                shape="badge"
                size="sm"
                :icon-leading="metric.delta >= 0 ? TrendingUp : TrendingDown"
                class="tabular-nums"
              >
                {{ formatDelta(metric.delta) }}
              </Badge>
            </dd>
          </div>
        </dl>
        <Sparkline
          :data="series"
          intent="primary"
          area
          :height="96"
          class="mt-4"
        />
      </div>

      <div
        v-if="notification"
        class="absolute top-0 right-0 hidden w-60 items-start gap-3 rounded-lg border border-border bg-popover p-3 text-popover-foreground shadow-xl @md:flex"
      >
        <span
          class="flex size-8 shrink-0 items-center justify-center rounded-full bg-primary text-primary-foreground"
        >
          <Check class="size-4" />
        </span>
        <span class="flex min-w-0 flex-col">
          <span class="truncate text-body-sm font-semibold">
            {{ notification.title }}
          </span>
          <span
            v-if="notification.description"
            class="truncate text-caption text-muted-foreground"
          >
            {{ notification.description }}
          </span>
        </span>
      </div>

      <div
        v-if="items.length"
        class="absolute bottom-0 left-6 hidden w-60 rounded-lg border border-border bg-card p-2 text-card-foreground shadow-xl @md:block"
      >
        <p
          class="px-2 pt-1 pb-2 text-caption font-medium text-muted-foreground"
        >
          {{ listTitle }}
        </p>
        <ul class="flex flex-col">
          <li
            v-for="item in items"
            :key="item.name"
            class="flex items-center gap-3 rounded-md px-2 py-1"
          >
            <Avatar :initials="initials(item)" size="xs" />
            <span class="flex min-w-0 flex-1 flex-col">
              <span class="truncate text-body-sm font-medium">
                {{ item.name }}
              </span>
              <span
                v-if="item.detail"
                class="truncate text-caption text-muted-foreground"
              >
                {{ item.detail }}
              </span>
            </span>
            <span class="shrink-0 text-body-sm font-semibold tabular-nums">
              {{ item.value }}
            </span>
          </li>
        </ul>
      </div>
    </div>
  </div>
</template>
