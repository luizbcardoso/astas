<script setup lang="ts">
defineProps<{ missing?: boolean }>();
</script>

<template>
  <svg aria-hidden="true" viewBox="14 -24 540 540" class="text-foreground">
    <g fill="currentColor">
      <circle cx="250" cy="262" r="82" />
      <circle cx="108" cy="122" r="58" />
      <circle cx="450" cy="334" r="40" />
      <circle cx="330" cy="452" r="46" />
      <circle cx="94" cy="414" r="72" />
    </g>
    <path d="M191.6,204.4 L149.3,162.7 M327.2,289.8 L412.4,320.5 M281.8,337.6 L312.1,409.6 M191.3,319.2 L145.6,363.8" fill="none" stroke="currentColor" stroke-width="34" stroke-linecap="round" />
    <g v-if="missing" fill="none" stroke-linecap="round">
      <path d="M306.1,202.2 L327,180" stroke="currentColor" stroke-width="34" />
      <circle cx="412" cy="90" r="54" stroke-width="14" stroke-dasharray="27 29.55" class="stroke-primary" />
    </g>
    <g v-else transform="translate(250 262) rotate(-46.8)" stroke-width="4" stroke-linejoin="round">
      <path d="M70,-15 H142 L122,-3 L134,3 L112,15 H70 Z" fill="currentColor" stroke="currentColor" />
      <g transform="translate(72 10) rotate(22 131 0)" class="fill-primary stroke-primary">
        <path d="M190,-15 H142 L122,-3 L134,3 L112,15 H190 Z" />
        <circle cx="232" cy="0" r="54" />
      </g>
      <path d="M166,-30 l14,-5 l2,13 l-11,4 Z" fill="currentColor" stroke="currentColor" />
      <path d="M150,34 l12,-5 l4,11 l-9,6 Z" class="fill-primary stroke-primary" />
    </g>
  </svg>
</template>
