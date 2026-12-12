<script setup lang="ts">
import { ChevronRight } from "@lucide/vue";
import { computed } from "vue";
import { useDashboard } from "@/composables/useDashboard";
import { DOMAIN_AREA, fieldKey } from "@/openalex";

const props = defineProps<{ path: string[]; works?: number }>();
const { t } = useDashboard();
const domain = computed(() => (DOMAIN_AREA[props.path[0]] ? t(`areas.${DOMAIN_AREA[props.path[0]]}`) : props.path[0]));
const field = computed(() => t(fieldKey(props.path[1] ?? ""), props.path[1] ?? ""));
</script>

<template>
  <div class="flex flex-col gap-1">
    <p class="flex items-baseline justify-between gap-4">
      <span class="text-body-md font-medium text-pretty" lang="en">{{ path[3] }}</span>
      <span v-if="works !== undefined" class="shrink-0 text-body-sm text-muted-foreground tabular-nums">{{ t("topics.size", works) }}</span>
    </p>
    <p class="text-body-sm text-pretty text-muted-foreground">{{ domain }} <ChevronRight aria-hidden="true" class="mx-0.5 inline size-3.5 align-[-0.15em]" /> {{ field }} <ChevronRight aria-hidden="true" class="mx-0.5 inline size-3.5 align-[-0.15em]" /> <span lang="en">{{ path[2] }}</span></p>
  </div>
</template>
