<script setup lang="ts">
import { ExternalLink, FileText } from "@lucide/vue";
import { computed, ref, watch } from "vue";
import { useI18n } from "vue-i18n";
import { useRoute } from "vue-router";
import { api } from "@/api";
import ArticleList from "@/components/ArticleList.vue";
import OpenAlexPath from "@/components/OpenAlexPath.vue";
import PageState from "@/components/PageState.vue";
import SdgTag from "@/components/SdgTag.vue";
import TopicTag from "@/components/TopicTag.vue";
import WorkItem from "@/components/WorkItem.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useResource } from "@/composables/useResource";
import { Badge } from "@/ui/badge";
import { Breadcrumb, BreadcrumbItem, BreadcrumbLink, BreadcrumbList, BreadcrumbPage, BreadcrumbSeparator } from "@/ui/breadcrumb";
import { Button } from "@/ui/button";
import { DescriptionDetails, DescriptionItem, DescriptionList, DescriptionTerm } from "@/ui/description-list";
import { PageHeader } from "@/ui/page-header";
import { SectionHeader } from "@/ui/section-header";

const { t, slug, to, text, language, degree } = useDashboard();
const { d } = useI18n();
const route = useRoute();
const id = computed(() => String(route.params.id));
const { data, state, reload } = useResource(() => [slug.value, id.value], () => api.work(slug.value, id.value));
const expanded = ref(false);
watch(id, () => (expanded.value = false));

const english = computed(() => language.value === "en");
const abstract = computed(() => (english.value && data.value?.abstract_en ? data.value.abstract_en : data.value?.abstract_pt) ?? data.value?.abstract_en ?? "");
const abstractLang = computed(() => (english.value && data.value?.abstract_en) || !data.value?.abstract_pt ? "en" : "pt-BR");
const abstractAi = computed(() => abstractLang.value === "en" && Boolean(data.value?.ai.abstract_en));
const keywordsAi = computed(() => english.value && Boolean(data.value?.keywords_en.length) && Boolean(data.value?.ai.keywords_en));
const keywords = computed(() => (english.value && data.value?.keywords_en.length ? data.value.keywords_en : data.value?.keywords_pt) ?? []);
</script>

<template>
  <article class="flex flex-col gap-8">
    <Breadcrumb>
      <BreadcrumbList>
        <BreadcrumbItem>
          <BreadcrumbLink as-child><RouterLink :to="to('works')" class="inline-flex items-center">{{ t("pages.works") }}</RouterLink></BreadcrumbLink>
        </BreadcrumbItem>
        <BreadcrumbSeparator />
        <BreadcrumbItem class="min-w-0"><BreadcrumbPage class="block max-w-[32ch] truncate" :lang="data ? 'pt-BR' : undefined">{{ data?.title ?? t("works.one") }}</BreadcrumbPage></BreadcrumbItem>
      </BreadcrumbList>
    </Breadcrumb>

    <PageState :state="state" @retry="reload" />
    <template v-if="state === 'ready' && data">
      <PageHeader :title="data.title" lang="pt-BR" :bordered="false" class="max-w-4xl">
        <template #breadcrumb>
          <p class="text-body-sm font-medium text-muted-foreground" :lang="language">{{ degree(data.degree) }}<template v-if="data.year"> · {{ data.year }}</template></p>
        </template>
        <template v-if="data.title_en" #meta>
          <span class="text-body-md" lang="en">{{ data.title_en }}</span>
          <Badge v-if="data.ai.title_en" variant="soft" intent="neutral" :lang="language">{{ t("works.aiTranslation") }}</Badge>
        </template>
      </PageHeader>

      <section class="flex flex-col gap-2" aria-labelledby="sdgs">
        <h2 id="sdgs" class="sr-only">{{ t("sdg.heading") }}</h2>
        <ul v-if="data.sdgs.length" class="flex flex-wrap gap-2">
          <li v-for="sdg in data.sdgs" :key="sdg.id" class="max-w-full"><SdgTag :sdg="sdg" /></li>
        </ul>
        <p v-else class="text-body-sm text-muted-foreground">{{ t("sdg.none") }}</p>
        <p class="text-caption text-muted-foreground">
          {{ data.sdgs.length ? t("sdg.note") : t("sdg.noteEmpty") }}
          <RouterLink :to="to('method')" class="underline underline-offset-4">{{ t("sdg.how") }} →</RouterLink>
        </p>
      </section>

      <div class="flex flex-wrap gap-3">
        <Button v-if="data.source_url" as="a" :href="data.source_url" target="_blank" rel="noopener" variant="outline" :icon-trailing="ExternalLink">
          {{ t("works.openTede") }}<span class="sr-only">{{ t("a11y.newTab") }}</span>
        </Button>
        <Button v-if="data.pdf_url" as="a" :href="data.pdf_url" target="_blank" rel="noopener" variant="outline" :icon-leading="FileText">
          {{ t("works.pdf") }}<span class="sr-only">{{ t("a11y.newTab") }}</span>
        </Button>
        <Badge v-if="data.access === 'embargoed'" variant="soft" intent="warning" class="self-center">{{ t("works.embargoed") }}</Badge>
      </div>

      <DescriptionList class="max-w-2xl">
        <DescriptionItem>
          <DescriptionTerm>{{ t("works.author") }}</DescriptionTerm>
          <DescriptionDetails class="text-foreground">{{ data.authors.join(", ") }}</DescriptionDetails>
        </DescriptionItem>
        <DescriptionItem v-if="data.defended_on">
          <DescriptionTerm>{{ t("works.defended") }}</DescriptionTerm>
          <DescriptionDetails class="text-foreground">{{ d(new Date(`${data.defended_on}T12:00:00`), { dateStyle: "long" }) }}</DescriptionDetails>
        </DescriptionItem>
        <DescriptionItem v-if="data.advisors.length">
          <DescriptionTerm>{{ t("works.advisor") }}</DescriptionTerm>
          <DescriptionDetails class="text-foreground">{{ data.advisors.join(", ") }}</DescriptionDetails>
        </DescriptionItem>
        <DescriptionItem v-if="data.co_advisors.length">
          <DescriptionTerm>{{ t("works.coAdvisor") }}</DescriptionTerm>
          <DescriptionDetails class="text-foreground">{{ data.co_advisors.join(", ") }}</DescriptionDetails>
        </DescriptionItem>
        <DescriptionItem v-if="data.line">
          <DescriptionTerm>{{ t("lines.work") }}</DescriptionTerm>
          <DescriptionDetails class="flex flex-wrap items-center gap-x-2 gap-y-1 text-foreground">
            <RouterLink v-if="data.line.id !== null && data.line.label" :to="to('works', {}, { line: data.line.id })" :lang="text(data.line.label).lang" class="underline underline-offset-4">{{ text(data.line.label).text }}</RouterLink>
            <span v-else>{{ t("lines.workNone") }}</span>
            <Badge v-if="data.line.ai" variant="soft" intent="neutral">{{ t("topics.ai") }}</Badge>
            <span v-else class="text-body-sm text-muted-foreground">{{ t("lines.workSource") }}</span>
          </DescriptionDetails>
        </DescriptionItem>
        <DescriptionItem v-if="data.committee.length">
          <DescriptionTerm>{{ t("works.committee") }}</DescriptionTerm>
          <DescriptionDetails class="text-foreground">{{ data.committee.join(", ") }}</DescriptionDetails>
        </DescriptionItem>
      </DescriptionList>

      <section v-if="keywords.length" class="flex flex-col gap-3">
        <SectionHeader :title="t('works.keywords')" :bordered="false">
          <template v-if="keywordsAi" #badge><Badge variant="soft" intent="neutral">{{ t("works.aiTranslation") }}</Badge></template>
        </SectionHeader>
        <ul class="flex flex-wrap gap-2" :lang="english && data.keywords_en.length ? 'en' : 'pt-BR'">
          <li v-for="word in keywords" :key="word"><Badge variant="modern" intent="neutral">{{ word }}</Badge></li>
        </ul>
      </section>

      <section class="flex max-w-prose flex-col gap-3">
        <SectionHeader :title="t('works.abstract')" :bordered="false">
          <template v-if="abstractAi" #badge><Badge variant="soft" intent="neutral">{{ t("works.aiTranslation") }}</Badge></template>
        </SectionHeader>
        <template v-if="abstract">
          <p id="resumo" class="text-body-md" :class="expanded ? '' : 'line-clamp-5'" :lang="abstractLang">{{ abstract }}</p>
          <Button variant="link" class="self-start px-0" aria-controls="resumo" :aria-expanded="expanded" @click="expanded = !expanded">
            {{ expanded ? t("works.less") : t("works.more") }}
          </Button>
        </template>
        <p v-else class="text-body-md text-muted-foreground">{{ t("works.noAbstract") }}</p>
      </section>

      <section class="flex flex-col gap-3">
        <SectionHeader :title="t('works.topics')" :bordered="false" />
        <ul class="flex flex-col gap-2">
          <li v-for="topic in data.topics" :key="topic.code" class="flex flex-wrap items-baseline gap-2">
            <TopicTag :code="topic.code" :label="topic.label" underline />
            <Badge variant="soft" :intent="topic.primary ? 'primary' : 'neutral'">{{ topic.primary ? t("works.primary") : t("works.secondary") }}</Badge>
          </li>
        </ul>
        <div v-if="data.openalex.length" class="flex flex-col gap-1">
          <p class="text-body-sm text-muted-foreground">{{ t("works.openalex") }}</p>
          <OpenAlexPath :path="data.openalex" />
        </div>
      </section>

      <section v-if="data.similar.length" class="flex flex-col gap-2">
        <SectionHeader :title="t('works.similar')" :description="t('works.similarNote')" :bordered="false" />
        <ul>
          <WorkItem v-for="work in data.similar" :key="work.id" :work="work" :hide-topic="work.topic?.code === data.topics.find((topic) => topic.primary)?.code" />
        </ul>
      </section>

      <section class="flex flex-col gap-2">
        <SectionHeader :title="t('works.literature')" :description="t('works.literatureNote')" :bordered="false" />
        <ArticleList v-if="data.literature.length" :items="data.literature" />
        <p v-else class="text-body-sm text-muted-foreground">{{ t("works.noLiterature") }}</p>
      </section>
    </template>
  </article>
</template>
