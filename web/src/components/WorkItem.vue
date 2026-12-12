<script setup lang="ts">
import { ChevronRight } from "@lucide/vue";
import type { WorkCard } from "@/api";
import TopicTag from "@/components/TopicTag.vue";
import { useDashboard } from "@/composables/useDashboard";

defineProps<{ work: WorkCard; note?: string; hideTopic?: boolean; showMissingTopic?: boolean; sameYear?: boolean }>();
const { t, to, degree, language } = useDashboard();
</script>

<template>
  <li class="@container border-b border-border last:border-b-0">
    <div class="relative my-1.5 grid gap-x-3 rounded-lg p-3 transition-colors duration-75 has-[.work-link:hover]:bg-foreground/[0.07] @md:grid-cols-[3.25rem_minmax(0,1fr)] @4xl:gap-x-6" :class="hideTopic ? '@4xl:grid-cols-[4rem_minmax(0,1fr)]' : '@4xl:grid-cols-[4rem_minmax(0,1fr)_20rem]'">
      <p class="text-body-md font-medium text-muted-foreground tabular-nums"><span :class="sameYear && 'sr-only'">{{ work.year ?? t("works.noYear") }}</span></p>
      <div class="flex min-w-0 flex-col gap-1">
        <RouterLink
          :to="to('work', { id: work.id })"
          class="work-link rounded-sm text-body-md font-semibold text-foreground outline-none after:absolute after:inset-0 after:rounded-lg hover:text-primary-text focus-visible:after:ring-2 focus-visible:after:ring-ring"
          lang="pt-BR"
        >
          {{ work.title }}
        </RouterLink>
        <p v-if="language === 'en' && work.title_en" class="text-body-sm text-muted-foreground" lang="en">{{ work.title_en }}</p>
        <p class="flex flex-wrap gap-x-4 text-body-sm text-muted-foreground">
          <span>{{ work.author }}</span><span>{{ degree(work.degree) }}</span><span v-if="note">{{ note }}</span>
        </p>
      </div>
      <div v-if="!hideTopic && (work.topic || showMissingTopic)" class="mt-2 min-w-0 @md:col-start-2 @4xl:col-start-3 @4xl:mt-0 @4xl:self-center">
        <TopicTag v-if="work.topic" :code="work.topic.code" :label="work.topic.label" :area="work.topic.area" class="relative -mx-2.5 -my-1.5 flex! max-w-none! justify-between rounded-lg! px-2.5 py-1.5 hover:bg-foreground/[0.07]">
          <ChevronRight aria-hidden="true" class="size-4 shrink-0 text-muted-foreground" />
        </TopicTag>
        <p v-else class="text-body-sm text-muted-foreground">{{ t("works.noTopic") }}</p>
      </div>
    </div>
  </li>
</template>
