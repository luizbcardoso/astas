<script setup lang="ts">
import { computed, inject } from "vue";
import { useI18n } from "vue-i18n";
import { api } from "@/api";
import PageState from "@/components/PageState.vue";
import ResearchLines from "@/components/ResearchLines.vue";
import SdgWheel from "@/components/SdgWheel.vue";
import SearchForm from "@/components/SearchForm.vue";
import TopicChanges from "@/components/TopicChanges.vue";
import TopicsByArea from "@/components/TopicsByArea.vue";
import WorksByYear from "@/components/WorksByYear.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useResource } from "@/composables/useResource";
import { BANNER_COLOR, PROGRAM, programArea } from "@/program";
import { SectionHeader } from "@/ui/section-header";

const { t, slug, to, text, number } = useDashboard();
const { d } = useI18n();
const program = inject(PROGRAM);
const logo = computed(() => program?.value?.logo?.vertical_on_dark);
const { data, state, reload } = useResource(slug, () => api.overview(slug.value));
const { data: map } = useResource(slug, () => api.map(slug.value));

const title = computed(() => {
  const name = text(program?.value?.name);
  return { ...name, text: programArea(name.text) };
});
const updated = computed(() => program?.value?.published_at
  ? d(new Date(program.value.published_at), { day: "2-digit", month: "short", year: "numeric" })
  : undefined);
const lead = computed(() => {
  if (!data.value || !program?.value) return undefined;
  const year = program.value.founded_on?.slice(0, 4);
  return t(year ? "home.lead" : "home.leadUndated", { name: text(program.value.name).text, acronym: program.value.acronym, year, topics: data.value.topics.length });
});
const facts = computed(() => {
  const stats = data.value!.stats;
  const share = (works: number) => `${Math.round((100 * works) / Math.max(stats.works, 1))}%`;
  return [
    { value: number(stats.advisors), label: t("home.advisors", stats.advisors) },
    { value: share(stats.open_access), label: t("home.openAccess", { n: number(stats.open_access) }) },
    { value: share(stats.co_supervised), label: t("home.coSupervised", { n: number(stats.co_supervised) }) },
  ];
});
</script>

<template>
  <article class="flex flex-col gap-14">
    <header class="relative isolate flex flex-col justify-center overflow-hidden rounded-2xl bg-(--banner) px-5 py-10 text-white tablet:min-h-104 tablet:px-10" :style="{ '--banner': BANNER_COLOR[slug] ?? 'var(--color-blue-spark-800)' }">
      <img v-if="!(slug in BANNER_COLOR)" src="/brand/astas/astas-icon-solid-on-dark.svg" alt="" class="absolute -right-16 -bottom-20 -z-10 hidden size-96 opacity-15 tablet:block">
      <div v-else aria-hidden="true" class="absolute inset-0 -z-10 bg-cover bg-[position:70%_60%] opacity-30" :style="{ backgroundImage: `url(/brand/programs/${slug}-banner.webp)` }" />
      <div v-if="slug in BANNER_COLOR" aria-hidden="true" class="absolute inset-0 -z-10 bg-(--banner)/50 tablet:bg-transparent tablet:bg-linear-to-r tablet:from-(--banner) tablet:via-(--banner)/70 tablet:via-50% tablet:to-transparent tablet:to-80%" />
      <div>
        <h1 class="max-w-4xl text-balance text-heading-1 font-bold tracking-tight min-[360px]:text-display-sm desktop:text-6xl" :lang="title.lang">{{ title.text }}</h1>
        <p v-if="lead" class="mt-4 max-w-xl text-body-lg text-pretty text-white/85">{{ lead }}</p>
        <SearchForm :label="t('search.explore')" class="mt-8 max-w-xl" />
      </div>
      <img v-if="logo" :src="`/${logo}`" alt="" width="129" height="160" class="absolute right-8 bottom-7 hidden h-36 w-auto desktop:block" />
    </header>

    <PageState :state="state" @retry="reload" />
    <template v-if="state === 'ready' && data">
      <section v-if="data.topics.length" class="flex flex-col gap-6">
        <SectionHeader :title="t('home.featured')" :bordered="false" class="gap-1">
          <p class="text-body-sm text-muted-foreground">{{ t("home.featuredNote") }} <RouterLink :to="to('topics')" class="font-semibold text-primary-text transition-opacity hover:opacity-80">{{ t("home.allTopics", { n: data.topics.length }) }}</RouterLink></p>
        </SectionHeader>
        <TopicsByArea :topics="data.topics" :points="map?.points" />
      </section>

      <section v-if="data.grew.length || data.shrank.length" class="flex flex-col gap-6 border-t border-border pt-10">
        <SectionHeader :title="t('home.changed')" :description="t('home.changedNote')" :bordered="false" class="max-w-prose" />
        <TopicChanges :overview="data" />
      </section>

      <section :aria-label="t('home.perYear')" class="flex flex-col gap-8 rounded-2xl bg-blue-spark-800 px-5 py-8 text-white tablet:px-8">
        <WorksByYear v-if="data.per_year.length" :stats="data.stats" :years="data.per_year" />
        <dl class="grid gap-x-8 gap-y-4 tablet:grid-cols-3">
          <div v-for="fact in facts" :key="fact.label" class="flex items-baseline gap-3">
            <dt class="order-last text-body-sm text-white/85">{{ fact.label }}</dt>
            <dd class="text-2xl font-semibold tabular-nums">{{ fact.value }}</dd>
          </div>
        </dl>
      </section>

      <div class="grid gap-x-12 gap-y-14 desktop:grid-cols-2">
        <section v-if="data.lines.lines.some((line) => line.works)" class="flex flex-col gap-6">
          <SectionHeader :title="t('lines.title')" :description="t('lines.note')" :bordered="false" />
          <ResearchLines :lines="data.lines" />
        </section>
        <section class="flex flex-col items-start gap-6">
          <SectionHeader :title="t('home.sdgs')" :bordered="false" class="gap-1">
            <p class="text-body-sm text-muted-foreground">{{ data.sdgs.length ? t("home.sdgsNote", { n: number(data.stats.with_sdg), total: number(data.stats.works) }) : t("home.noSdgs") }} <RouterLink :to="to('method')" class="font-semibold text-primary-text transition-opacity hover:opacity-80">{{ t("sdg.how") }}</RouterLink></p>
          </SectionHeader>
          <SdgWheel v-if="data.sdgs.length" :sdgs="data.sdgs" class="w-full desktop:min-h-76" />
        </section>
      </div>

      <p v-if="updated" class="text-body-sm text-muted-foreground">{{ t("home.updated", { date: updated }) }}</p>
    </template>
  </article>
</template>
