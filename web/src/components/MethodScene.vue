<script setup lang="ts">
import { AREA_ICON } from "@/areas";
import OriginBadge from "@/components/OriginBadge.vue";

export type Scene = "collect" | "read" | "group" | "compare";
defineProps<{ scene: Scene }>();

const INDIGO = "var(--color-electric-indigo-500)";
const YELLOW = "var(--color-sizzling-sunrise-200)";
const piles = [
  { x: 58, y: 66, color: INDIGO, deep: "var(--color-electric-indigo-800)", icon: AREA_ICON.physical_sciences },
  { x: 160, y: 56, color: "var(--color-electric-crimson-500)", deep: "var(--color-electric-crimson-900)", icon: AREA_ICON.health_sciences },
  { x: 262, y: 68, color: "var(--color-green-bell-pepper-500)", deep: "var(--color-green-bell-pepper-700)", icon: AREA_ICON.life_sciences },
  { x: 108, y: 164, color: "var(--color-sizzling-sunrise-300)", deep: "var(--color-sizzling-sunrise-500)", icon: AREA_ICON.social_sciences },
  { x: 212, y: 166, color: "var(--color-obsidian-500)", deep: "var(--color-obsidian-700)", icon: AREA_ICON.multidisciplinary },
];
const sheets = [
  { x: 34, y: 48, turn: -14, pile: 2 },
  { x: 92, y: 38, turn: 8, pile: 0 },
  { x: 154, y: 50, turn: -5, pile: 3 },
  { x: 218, y: 38, turn: 12, pile: 1 },
  { x: 282, y: 52, turn: -9, pile: 4 },
  { x: 42, y: 118, turn: 10, pile: 1 },
  { x: 104, y: 108, turn: -8, pile: 4 },
  { x: 166, y: 120, turn: 7, pile: 2 },
  { x: 230, y: 108, turn: -6, pile: 0 },
  { x: 290, y: 122, turn: 9, pile: 3 },
  { x: 30, y: 188, turn: -7, pile: 3 },
  { x: 94, y: 180, turn: 11, pile: 2 },
  { x: 156, y: 190, turn: -10, pile: 0 },
  { x: 220, y: 178, turn: 5, pile: 4 },
  { x: 280, y: 192, turn: -12, pile: 1 },
];
const reading = [0.9, 1, 0.55, 1, 0.8, 1, 0.65, 0.95, 0.4];
const marked = [1, 4, 6];
</script>

<template>
  <svg aria-hidden="true" viewBox="0 0 320 230" class="block w-full bg-(--sky) [--sky:var(--color-blue-spark-200)] dark:[--sky:var(--color-blue-spark-300)]">
    <template v-if="scene === 'collect'">
      <g v-for="sheet in sheets" :key="sheet.x" :transform="`translate(${sheet.x} ${sheet.y}) rotate(${sheet.turn}) scale(0.85)`">
        <path d="M-23-15h46v42a4 4 0 0 1-4 4h-38a4 4 0 0 1-4-4z" fill="#fff" />
        <path d="M-23-27a4 4 0 0 1 4-4h38a4 4 0 0 1 4 4v13h-46z" :fill="piles[sheet.pile]?.color" />
        <path d="M-15-4h30M-15 5h30M-15 14h18" stroke="var(--color-obsidian-300)" stroke-width="3" stroke-linecap="round" />
      </g>
    </template>
    <template v-else-if="scene === 'read'">
      <g transform="translate(112 115) rotate(-4)">
        <path d="M-64-61H64V79a7 7 0 0 1-7 7H-57a7 7 0 0 1-7-7z" fill="#fff" />
        <path d="M-64-79a7 7 0 0 1 7-7H57a7 7 0 0 1 7 7v19H-64z" :fill="INDIGO" />
        <g v-for="(length, index) in reading" :key="index">
          <rect v-if="marked.includes(index)" x="-52" :y="-49 + index * 14" :width="104 * length" height="11" rx="3" :fill="YELLOW" />
          <path :d="`M-46 ${-43.5 + index * 14}h${104 * length - 12}`" :stroke="marked.includes(index) ? 'var(--color-obsidian-800)' : 'var(--color-obsidian-300)'" stroke-width="3.5" stroke-linecap="round" />
        </g>
      </g>
      <g transform="translate(232 124) rotate(5)">
        <rect x="-50" y="-34" width="100" height="68" rx="7" :fill="YELLOW" />
        <path d="M-36-14h72M-36 1h60M-36 16h38" stroke="var(--color-obsidian-800)" stroke-width="4" stroke-linecap="round" />
      </g>
    </template>
    <template v-else-if="scene === 'group'">
      <g v-for="pile in piles" :key="pile.color" :transform="`translate(${pile.x} ${pile.y})`">
        <g v-for="turn in [-16, 0, 16]" :key="turn" :transform="`rotate(${turn} 0 44)`">
          <rect x="-24" y="-38" width="48" height="64" rx="5" fill="var(--sky)" />
          <path d="M-22-21h44v41a4 4 0 0 1-4 4h-36a4 4 0 0 1-4-4z" fill="#fff" />
          <path d="M-22-32a4 4 0 0 1 4-4h36a4 4 0 0 1 4 4v12h-44z" :fill="pile.color" />
          <path d="M-15-10h30M-15-1h30" stroke="var(--color-obsidian-300)" stroke-width="3" stroke-linecap="round" />
        </g>
        <circle cy="20" r="20" fill="#fff" stroke="var(--sky)" stroke-width="3" />
        <component :is="pile.icon" x="-13" y="7" :size="26" :color="pile.deep" />
      </g>
    </template>
    <template v-else>
      <foreignObject x="40" y="84" width="240" height="240" transform="rotate(18 160 204)"><OriginBadge origin="world" class="size-full!" /></foreignObject>
      <g transform="rotate(-28 160 204)">
        <circle cx="160" cy="84" r="41" fill="var(--sky)" />
        <foreignObject x="124" y="48" width="72" height="72"><OriginBadge origin="program" class="size-full! [&>span]:bg-blue-spark-800! [&>span]:text-white!" /></foreignObject>
      </g>
      <g transform="rotate(28 160 204)">
        <circle cx="160" cy="84" r="41" fill="var(--sky)" />
        <foreignObject x="124" y="48" width="72" height="72"><OriginBadge origin="brazil" class="size-full!" /></foreignObject>
      </g>
    </template>
  </svg>
</template>
