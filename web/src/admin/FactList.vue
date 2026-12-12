<script setup lang="ts">
defineProps<{ facts: { label: string; value: string | number }[] }>();
</script>

<template>
  <dl class="grid grid-cols-2 print:grid-cols-4 gap-x-8 gap-y-5 tablet:grid-cols-4">
    <div v-for="fact in facts" :key="fact.label" class="flex min-w-0 flex-col">
      <dt class="order-last text-body-sm text-pretty text-muted-foreground">{{ fact.label }}</dt>
      <dd class="text-2xl font-semibold tabular-nums">{{ fact.value }}</dd>
    </div>
  </dl>
</template>
