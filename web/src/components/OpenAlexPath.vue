<script setup lang="ts">
import { computed } from "vue";
import { useDashboard } from "@/composables/useDashboard";
import { DOMAIN_AREA, fieldKey } from "@/openalex";

/**
 * "Grande área › Campo › Subcampo › Tópico" on one line: the domain and the field in the page's
 * language, the subfield and the topic with OpenAlex's English names (lang="en"); in Portuguese only the two
 * translated names follow in OpenAlex's English, smaller (the whole path again repeated subfield and topic).
 */
const props = defineProps<{ path: string[]; works?: number }>();
const { t, language } = useDashboard();
const domain = computed(() => (DOMAIN_AREA[props.path[0]] ? t(`areas.${DOMAIN_AREA[props.path[0]]}`) : props.path[0]));
const field = computed(() => t(fieldKey(props.path[1] ?? ""), props.path[1] ?? ""));
</script>

<template>
  <div class="flex flex-col gap-0.5">
    <p class="text-body-md">
      {{ domain }} › {{ field }} › <span lang="en">{{ path[2] }}</span> › <span lang="en" class="font-medium">{{ path[3] }}</span>
    </p>
    <p class="text-body-sm text-muted-foreground">
      <template v-if="works !== undefined">{{ t("topics.size", works) }}</template>
      <template v-if="works !== undefined && language !== 'en'"> · </template>
      <span v-if="language !== 'en'" lang="en">{{ path[0] }} › {{ path[1] }}</span>
    </p>
  </div>
</template>
