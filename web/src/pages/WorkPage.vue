<script setup lang="ts">
import { ExternalLink, FileText } from "@lucide/vue";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import { api } from "@/api";
import ArticleList from "@/components/ArticleList.vue";
import OpenAlexPath from "@/components/OpenAlexPath.vue";
import PageCrumbs from "@/components/PageCrumbs.vue";
import PageState from "@/components/PageState.vue";
import SdgList from "@/components/SdgList.vue";
import TopicCard from "@/components/TopicCard.vue";
import WorkItem from "@/components/WorkItem.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useResource } from "@/composables/useResource";
import { Badge } from "@/ui/badge";
import { Button } from "@/ui/button";
import { PageHeader } from "@/ui/page-header";
import { SectionHeader } from "@/ui/section-header";

const { t, slug, to, text, language, degree } = useDashboard();
const { d } = useI18n();
const route = useRoute();
const id = computed(() => String(route.params.id));
const { data, state, reload } = useResource(() => [slug.value, id.value], () => api.work(slug.value, id.value));

const english = computed(() => language.value === "en");
const abstract = computed(() => {
  const { abstract_pt: pt, abstract_en: en, ai } = data.value!;
  return en && (english.value || !pt) ? { text: en, lang: "en", ai: Boolean(ai.abstract_en) } : { text: pt, lang: "pt-BR", ai: false };
});
const keywords = computed(() => {
  const { keywords_pt: pt, keywords_en: en, ai } = data.value!;
  return english.value && en.length ? { words: en, lang: "en", ai: Boolean(ai.keywords_en) } : { words: pt, lang: "pt-BR", ai: false };
});
const people = computed(() => [
  { term: t("works.advisor"), names: data.value!.advisors },
  { term: t("works.coAdvisor"), names: data.value!.co_advisors },
].filter((group) => group.names.length));

const LINK = "rounded-sm font-medium text-primary-text outline-none transition-opacity hover:opacity-80 focus-visible:ring-2 focus-visible:ring-ring";
</script>

<template>
  <article class="flex flex-col gap-14">
    <PageCrumbs v-if="state !== 'ready'" parent="works" :current="t('works.one')" />

    <PageState :state="state" @retry="reload" />
    <template v-if="state === 'ready' && data">
      <div class="grid grid-cols-1 gap-x-16 gap-y-10 desktop:grid-cols-[minmax(0,1fr)_22rem]">
        <PageHeader :title="data.title" lang="pt-BR" :bordered="false" class="[&_h1]:max-w-3xl [&_h1]:text-pretty">
          <template #breadcrumb><PageCrumbs parent="works" :current="data.title" lang="pt-BR" /></template>
          <template #meta>
            <span v-if="english && data.title_en" class="flex max-w-4xl basis-full flex-wrap items-center gap-x-3 gap-y-1">
              <span class="text-body-md" lang="en">{{ data.title_en }}</span>
              <Badge v-if="data.ai.title_en" variant="soft" intent="neutral" lang="en">{{ t("works.aiTranslation") }}</Badge>
            </span>
            <span class="basis-full text-body-lg text-foreground">{{ data.authors.join(", ") }}</span>
            <span :lang="language">{{ degree(data.degree) }}</span>
            <span v-if="data.defended_on" :lang="language">{{ t("works.defendedOn", { date: d(new Date(`${data.defended_on}T12:00:00`), { dateStyle: "long" }) }) }}</span>
            <span v-else-if="data.year" class="tabular-nums">{{ data.year }}</span>
          </template>
          <div v-if="data.pdf_url || data.source_url || data.access === 'embargoed'" class="flex flex-wrap items-center gap-3" :lang="language">
            <Button v-if="data.pdf_url" as="a" :href="data.pdf_url" target="_blank" rel="noopener" :icon-leading="FileText">
              {{ t("works.pdf") }}<span class="sr-only">{{ t("a11y.newTab") }}</span>
            </Button>
            <Button v-if="data.source_url" as="a" :href="data.source_url" target="_blank" rel="noopener" variant="outline" :icon-trailing="ExternalLink">
              {{ t("works.openTede") }}<span class="sr-only">{{ t("a11y.newTab") }}</span>
            </Button>
            <Badge v-if="data.access === 'embargoed'" variant="soft" intent="warning">{{ t("works.embargoed") }}</Badge>
          </div>
        </PageHeader>
        <section v-if="data.topics.length" class="flex flex-col gap-3">
          <h2 class="text-body-md font-semibold">{{ t("works.topics", data.topics.length) }}</h2>
          <ul class="flex flex-1 flex-col gap-3">
            <li v-for="topic in data.topics" :key="topic.code" class="flex flex-1"><TopicCard :topic="topic" /></li>
          </ul>
        </section>
      </div>

      <div class="grid gap-x-16 gap-y-14 border-t border-border pt-10 desktop:grid-cols-[minmax(0,1fr)_22rem]">
        <section class="flex flex-col gap-4">
          <SectionHeader :title="t('works.abstract')" :bordered="false">
            <template v-if="abstract.text && abstract.ai" #badge><Badge variant="soft" intent="neutral">{{ t("works.aiTranslation") }}</Badge></template>
          </SectionHeader>
          <p v-if="abstract.text" class="max-w-prose text-body-lg leading-relaxed whitespace-pre-line text-pretty" :lang="abstract.lang">{{ abstract.text }}</p>
          <p v-else class="text-body-md text-muted-foreground">{{ t("works.noAbstract") }}</p>
          <div v-if="keywords.words.length" class="mt-4 flex max-w-prose flex-col gap-3">
            <div class="flex flex-wrap items-center gap-3">
              <h3 class="text-body-sm font-semibold">{{ t("works.keywords") }}</h3>
              <Badge v-if="keywords.ai" variant="soft" intent="neutral">{{ t("works.aiTranslation") }}</Badge>
            </div>
            <ul class="flex flex-wrap gap-2" :lang="keywords.lang">
              <li v-for="word in keywords.words" :key="word" class="max-w-full">
                <RouterLink :to="to('works', {}, { q: word })" class="block rounded-lg bg-muted px-3 py-1.5 text-body-sm outline-none transition-colors duration-75 hover:bg-foreground/[0.14] focus-visible:ring-2 focus-visible:ring-ring">{{ word }}</RouterLink>
              </li>
            </ul>
          </div>
          <div v-if="!english && data.title_en" class="mt-4 flex max-w-prose flex-col gap-1">
            <h3 class="text-body-sm font-semibold">{{ t("works.titleEn") }}</h3>
            <p class="text-body-md text-pretty" lang="en">{{ data.title_en }}</p>
            <p v-if="data.ai.title_en" class="text-body-sm text-muted-foreground">{{ t("works.titleAi") }}</p>
          </div>
        </section>

        <aside :aria-label="t('works.about')" class="flex flex-col gap-8">
          <dl class="flex flex-col gap-5 text-body-md [&_dt]:text-body-sm [&_dt]:text-muted-foreground">
            <div v-for="group in people" :key="group.term" class="flex flex-col gap-0.5">
              <dt>{{ group.term }}</dt>
              <dd v-for="name in group.names" :key="name"><RouterLink :to="to('works', {}, { q: name })" :class="LINK">{{ name }}</RouterLink></dd>
            </div>
            <div v-if="data.committee.length" class="flex flex-col gap-0.5">
              <dt>{{ t("works.committee") }}</dt>
              <dd v-for="name in data.committee" :key="name">{{ name }}</dd>
            </div>
            <div v-if="data.line" class="flex flex-col gap-0.5">
              <dt>{{ t("lines.work") }}</dt>
              <dd class="text-pretty">
                <RouterLink v-if="data.line.id !== null && data.line.label" :to="to('works', {}, { line: data.line.id })" :lang="text(data.line.label).lang" :class="LINK">{{ text(data.line.label).text }}</RouterLink>
                <template v-else>{{ t("lines.workNone") }}</template>
              </dd>
              <dd class="text-body-sm text-muted-foreground">{{ data.line.ai ? t("lines.workAi") : t("lines.workSource") }}</dd>
            </div>
            <div v-if="data.openalex.length" class="flex flex-col gap-0.5">
              <dt>{{ t("works.world") }}</dt>
              <dd><OpenAlexPath :path="data.openalex" /></dd>
            </div>
          </dl>

          <section v-if="data.sdgs.length" class="flex flex-col gap-2">
            <h2 class="text-body-md font-semibold">{{ t("sdg.heading") }}</h2>
            <SdgList :sdgs="data.sdgs" class="-mx-3" />
            <p class="text-body-sm text-pretty text-muted-foreground">{{ t("sdg.note") }} <RouterLink :to="to('method')" :class="LINK">{{ t("sdg.how") }}</RouterLink></p>
          </section>
        </aside>
      </div>

      <section v-if="data.similar.length" class="flex flex-col gap-3 border-t border-border pt-10">
        <SectionHeader :title="t('works.similar')" :description="t('works.similarNote')" :bordered="false" />
        <ul>
          <WorkItem v-for="work in data.similar" :key="work.id" :work="work" />
        </ul>
      </section>

      <section v-if="data.literature.length" class="flex flex-col gap-3 border-t border-border pt-10">
        <SectionHeader :title="t('works.literature')" :description="t('works.literatureNote')" :bordered="false" />
        <ArticleList :items="data.literature" />
      </section>
    </template>
  </article>
</template>
