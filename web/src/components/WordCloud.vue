<script setup lang="ts">
import { computed, onMounted, ref } from "vue";
import type { Area, Keyword } from "@/api";
import { AREA_VAR } from "@/areas";
import { cloud, type Stamp } from "@/cloud";

const props = defineProps<{ words: Keyword[]; area: Area | null }>();

const PAD = 4;
const WEIGHT = 600;
const LONGEST = 22;
const MOST_WORDS = 22;
const [LEAST, MOST] = [13, 42];
const WIDEST = 270;
const STRETCH = 2;
const STRONG = 5;

const font = ref("");
onMounted(async () => {
  await document.fonts.ready;
  font.value = getComputedStyle(document.body).fontFamily;
});

const isUpright = (text: string, index: number) => index > 2 && index % 5 === 3 && text.length < 10;

function stamp(pen: CanvasRenderingContext2D, text: string, size: number, upright: boolean): Stamp {
  pen.font = `${WEIGHT} ${size}px ${font.value}`;
  const [long, tall] = [pen.measureText(text).width + 2 * PAD, size * 1.3 + 2 * PAD];
  const [width, height] = (upright ? [tall, long] : [long, tall]).map((side) => Math.ceil(side));
  pen.canvas.width = width;
  pen.canvas.height = height;
  pen.font = `${WEIGHT} ${size}px ${font.value}`;
  pen.textAlign = "center";
  pen.lineWidth = PAD;
  pen.lineJoin = "round";
  pen.translate(width / 2, height / 2);
  if (upright) pen.rotate(-Math.PI / 2);
  pen.fillText(text, 0, size * 0.3);
  pen.strokeText(text, 0, size * 0.3);
  const { data } = pen.getImageData(0, 0, width, height);
  const ink: Stamp["ink"] = [];
  for (let row = 0; row < height; row++) for (let column = 0; column < width; column++) {
    const at = (row * width + column) * 4 + 3;
    if (data[at]) ink.push([column, row]);
  }
  return { width, height, ink };
}

const drawing = computed(() => {
  const pen = document.createElement("canvas").getContext("2d", { willReadFrequently: true });
  if (!font.value || !pen || !props.words.length) return undefined;
  const chosen = props.words.filter((item) => item.word.length <= LONGEST).slice(0, MOST_WORDS);
  const top = chosen[0]?.works ?? 1;
  const words = chosen.map(({ word, works }, index) => {
    pen.font = `${WEIGHT} 100px ${font.value}`;
    const fit = (100 * WIDEST) / pen.measureText(word).width;
    const size = Math.min(LEAST + (MOST - LEAST) * (top > 1 ? (works - 1) / (top - 1) : 0.2) ** 0.8, fit);
    const upright = isUpright(word, index);
    return { word, size, upright, tone: index < STRONG ? "var(--tone)" : "var(--muted-foreground)", ...stamp(pen, word, size, upright) };
  }).sort((a, b) => b.size - a.size);
  const spots = cloud(words, STRETCH);
  const placed = words.flatMap((word, index) => {
    const spot = spots[index];
    return spot ? [{ ...word, left: spot.x, top: spot.y, x: spot.x + word.width / 2, y: spot.y + word.height / 2 }] : [];
  });
  const [left, above] = [Math.min(...placed.map((word) => word.left)), Math.min(...placed.map((word) => word.top))];
  const width = Math.max(...placed.map((word) => word.left + word.width)) - left;
  const height = Math.max(...placed.map((word) => word.top + word.height)) - above;
  return { placed, width, box: `${left} ${above} ${width} ${height}` };
});
</script>

<template>
  <div>
    <svg v-if="drawing" aria-hidden="true" :viewBox="drawing.box" class="mx-auto block w-full" :style="{ maxWidth: `${drawing.width}px`, '--tone': area ? AREA_VAR[area] : 'var(--primary)' }">
      <text v-for="item in drawing.placed" :key="item.word" :transform="`translate(${item.x} ${item.y})${item.upright ? ' rotate(-90)' : ''}`" :y="item.size * 0.3" text-anchor="middle" :font-size="item.size" :font-weight="WEIGHT" :style="{ fill: item.tone }">{{ item.word }}</text>
    </svg>
    <p class="sr-only">{{ words.map((item) => item.word).join(", ") }}</p>
  </div>
</template>
