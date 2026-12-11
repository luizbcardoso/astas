<script setup lang="ts">
import { Scatter } from "@unovis/ts";
import { VisScatter, VisXYContainer } from "@unovis/vue";
import { computed } from "vue";
import { useRouter } from "vue-router";
import type { MapPoint } from "@/api";
import { AREA_VAR } from "@/areas";
import { ChartContainer } from "@/charts/chart";
import { useDashboard } from "@/composables/useDashboard";

/**
 * the run's 2D map of the works, coloured by each work's large area, built on Unovis directly because FUSE's
 * Scatter Chart takes one colour for every point and has no point event. The chosen topic's points stay in
 * colour and grow; the others fade. The list below the map is the accessible path, so the drawing is aria-hidden
 * apart from its label; on desktop a point opens its work.
 */
const props = defineProps<{ points: MapPoint[]; chosen: string; label: string; height?: number }>();
const router = useRouter();
const { to } = useDashboard();
type Point = MapPoint & { on: boolean };

/** Chosen points drawn last, so they sit on top. */
const data = computed<Point[]>(() => props.points
  .map((point) => ({ ...point, on: !props.chosen || point.code === props.chosen }))
  .sort((a, b) => Number(a.on) - Number(b.on)));
const x = (d: Point) => d.x;
const y = (d: Point) => d.y;
const color = (d: Point) => (d.on ? AREA_VAR[d.area ?? "multidisciplinary"] : "var(--color-border)");
const size = (d: Point) => (d.on && props.chosen ? 10 : 7);
const stroke = (d: Point) => (d.on && props.chosen ? "var(--color-background)" : "transparent");
const events = { [Scatter.selectors.point]: { click: (d: Point) => router.push(to("work", { id: d.id })) } };
</script>

<template>
  <ChartContainer role="img" :aria-label="label">
    <div aria-hidden="true">
      <VisXYContainer :height="height ?? 360" :padding="{ top: 8, right: 8, bottom: 8, left: 8 }" :x-domain="[0, 1]" :y-domain="[0, 1]">
        <VisScatter :data="data" :x="x" :y="y" :color="color" :size="size" :stroke-color="stroke" :stroke-width="1.5" cursor="pointer" :events="events" />
      </VisXYContainer>
    </div>
  </ChartContainer>
</template>
