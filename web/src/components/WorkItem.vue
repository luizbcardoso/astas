<script setup lang="ts">
import type { WorkCard } from "@/api";
import TopicTag from "@/components/TopicTag.vue";
import { useDashboard } from "@/composables/useDashboard";

const props = defineProps<{ work: WorkCard; note?: string; hideTopic?: boolean; showMissingTopic?: boolean }>();
const { t, to, degree, language } = useDashboard();
</script>

<template>
  <li class="flex flex-col gap-2 border-b border-border py-5 first:pt-3 last:border-b-0">
    <RouterLink
      :to="to('work', { id: props.work.id })"
      class="block rounded-sm text-body-lg font-medium text-foreground underline decoration-muted-foreground/60 underline-offset-4 focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
      lang="pt-BR"
    >
      {{ props.work.title }}
    </RouterLink>
    <p v-if="language === 'en' && props.work.title_en" class="text-body-sm text-muted-foreground" lang="en">{{ props.work.title_en }}</p>
    <p class="text-body-sm text-muted-foreground">
      {{ props.work.author }}<template v-if="props.work.year"> · {{ props.work.year }}</template> · {{ degree(props.work.degree) }}<template v-if="note"> · {{ note }}</template>
    </p>
    <TopicTag v-if="props.work.topic && !hideTopic" :code="props.work.topic.code" :label="props.work.topic.label" :area="props.work.topic.area" underline />
    <p v-else-if="showMissingTopic && !hideTopic" class="text-body-sm text-muted-foreground">{{ t("works.noTopic") }}</p>
  </li>
</template>
