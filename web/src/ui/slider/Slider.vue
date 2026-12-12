<script setup lang="ts">
import { computed, onBeforeUnmount, type HTMLAttributes } from "vue";
import { SliderRoot, SliderTrack, SliderRange, SliderThumb } from "reka-ui";
import { cn } from "@/lib/utils";
import {
  sliderVariants,
  sliderTrackVariants,
  sliderThumbVariants,
  clampRangeThumb,
  type SliderVariants,
} from ".";

interface Props {
  min?: number;
  max?: number;
  step?: number;
  orientation?: "horizontal" | "vertical";
  dir?: "ltr" | "rtl";
  disabled?: boolean;
  minStepsBetweenThumbs?: number;
  size?: SliderVariants["size"];
  label?: string;
  thumbLabels?: string[];
  class?: HTMLAttributes["class"];
}

const props = withDefaults(defineProps<Props>(), {
  min: 0,
  max: 100,
  step: 1,
  orientation: "horizontal",
  dir: "ltr",
  minStepsBetweenThumbs: 1,
  size: "md",
});

const model = defineModel<number | number[]>();

defineOptions({ inheritAttrs: false });

const values = computed<number[]>(() => {
  if (Array.isArray(model.value)) return model.value;
  if (model.value != null) return [model.value];
  return [props.min];
});

const gap = computed(
  () => Math.max(props.minStepsBetweenThumbs, 0) * props.step,
);

let rootEl: HTMLElement | null = null;
let activeIndex: number | null = null;
let baseValues: number[] = [];

function roundToStep(value: number): number {
  const decimals = (String(props.step).split(".")[1] || "").length;
  const snapped =
    Math.round((value - props.min) / props.step) * props.step + props.min;
  const factor = 10 ** decimals;
  const rounded = Math.round(snapped * factor) / factor;
  return Math.min(Math.max(rounded, props.min), props.max);
}

function valueFromPointer(event: PointerEvent): number {
  if (!rootEl) return props.min;
  const rect = rootEl.getBoundingClientRect();
  const thumb = rootEl.querySelector<HTMLElement>('[role="slider"]');
  const thumbSize = thumb?.clientWidth ?? 0;
  let ratio: number;
  if (props.orientation === "vertical") {
    const usable = rect.height - thumbSize;
    ratio =
      usable > 0 ? 1 - (event.clientY - rect.top - thumbSize / 2) / usable : 0;
  } else {
    const usable = rect.width - thumbSize;
    ratio =
      usable > 0 ? (event.clientX - rect.left - thumbSize / 2) / usable : 0;
    if (props.dir === "rtl") ratio = 1 - ratio;
  }
  ratio = Math.min(Math.max(ratio, 0), 1);
  return roundToStep(props.min + ratio * (props.max - props.min));
}

function closestIndex(vals: number[], value: number): number {
  let index = 0;
  let best = Infinity;
  vals.forEach((current, i) => {
    const distance = Math.abs(current - value);
    if (distance < best) {
      best = distance;
      index = i;
    }
  });
  return index;
}

function thumbGap(): number {
  if (!rootEl) return gap.value;
  const rect = rootEl.getBoundingClientRect();
  const thumb = rootEl.querySelector<HTMLElement>('[role="slider"]');
  const thumbSize = thumb?.clientWidth ?? 0;
  const track = props.orientation === "vertical" ? rect.height : rect.width;
  const usable = track - thumbSize;
  const pixelGap =
    usable > 0 ? ((thumbSize + 6) / usable) * (props.max - props.min) : 0;
  return Math.max(gap.value, pixelGap);
}

function applyActive(value: number) {
  if (activeIndex === null) return;
  model.value = clampRangeThumb(
    baseValues,
    activeIndex,
    value,
    props.min,
    props.max,
    thumbGap(),
  );
}

function onPointermove(event: PointerEvent) {
  applyActive(valueFromPointer(event));
}

function stopDrag() {
  activeIndex = null;
  window.removeEventListener("pointermove", onPointermove);
  window.removeEventListener("pointerup", stopDrag);
  window.removeEventListener("pointercancel", stopDrag);
}

function onPointerdown(event: PointerEvent) {
  if (props.disabled || values.value.length < 2) return;
  rootEl = event.currentTarget as HTMLElement;
  baseValues = [...values.value];
  const value = valueFromPointer(event);
  activeIndex = closestIndex(baseValues, value);
  applyActive(value);
  window.addEventListener("pointermove", onPointermove);
  window.addEventListener("pointerup", stopDrag);
  window.addEventListener("pointercancel", stopDrag);
}

onBeforeUnmount(stopDrag);

const internal = computed<number[]>({
  get: () => values.value,
  set: (next) => {
    if (activeIndex !== null) return;
    model.value = Array.isArray(model.value) ? next : next[0];
  },
});
</script>

<template>
  <SliderRoot
    v-bind="$attrs"
    v-model="internal"
    :min="min"
    :max="max"
    :step="step"
    :orientation="orientation"
    :dir="dir"
    :disabled="disabled"
    :min-steps-between-thumbs="minStepsBetweenThumbs"
    :class="cn(sliderVariants(), props.class)"
    @pointerdown="onPointerdown"
  >
    <SliderTrack :class="sliderTrackVariants({ size })">
      <SliderRange
        class="absolute rounded-full bg-primary data-[orientation=horizontal]:h-full data-[orientation=vertical]:w-full"
      />
    </SliderTrack>
    <SliderThumb
      v-for="(_, index) in values"
      :key="index"
      :aria-label="thumbLabels?.[index] ?? label"
      :class="sliderThumbVariants({ size })"
    />
  </SliderRoot>
</template>
