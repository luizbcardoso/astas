<script setup lang="ts">
import { computed } from "vue";
import { api } from "@/api";
import PageState from "@/components/PageState.vue";
import TopicTag from "@/components/TopicTag.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useResource } from "@/composables/useResource";
import { TREND_COLUMNS, useTrend } from "@/composables/useTrend";
import { BarList } from "@/charts/bar-list";
import { Sparkline } from "@/charts/sparkline";
import { DOMAIN_AREA, fieldKey } from "@/openalex";
import { SOFT_DARK } from "@/notice";
import { Alert } from "@/ui/alert";
import { Card } from "@/ui/card";
import { PageHeader } from "@/ui/page-header";
import { SectionHeader } from "@/ui/section-header";
import { AREA_VAR } from "@/areas";

/** The program in OpenAlex's classification, each topic's trend against the world and Brazil, and
 * the works whose OpenAlex topic had few world publications around their year, always as an indication. */
const { t, slug, to, number, percent } = useDashboard();
const { change, columnName } = useTrend();
const { data, state, reload } = useResource(slug, () => api.world(slug.value));
const topics = useResource(slug, () => api.topics(slug.value));
const topicOf = computed(() => Object.fromEntries((topics.data.value?.topics ?? []).map((topic) => [topic.code, topic])));
const domainName = (name: string) => (DOMAIN_AREA[name] ? t(`areas.${DOMAIN_AREA[name]}`) : name);
const span = (periods: { program: number }[]) => `${percent(periods[0].program)} → ${percent(periods[periods.length - 1].program)}`;
</script>

<template>
  <article class="flex flex-col gap-10">
    <PageHeader :title="t('pages.world')" :description="t('world.lead')" :bordered="false" />

    <PageState :state="state" @retry="reload" />
    <template v-if="state === 'ready' && data">
      <Alert variant="soft" intent="info" :class="[SOFT_DARK.info, 'max-w-prose']">
        {{ t("world.coverage", { year: data.sparse.last_year ?? "—" }) }}
        <RouterLink :to="to('method')" class="underline underline-offset-4">{{ t("sdg.how") }}</RouterLink>
      </Alert>

      <div class="grid grid-cols-1 gap-10 desktop:grid-cols-3">
        <section class="flex min-w-0 flex-col gap-3">
          <SectionHeader :title="t('world.domains')" :description="t('world.classified', { n: number(data.classified) })" as="h2" :bordered="false" />
          <BarList :items="data.domains.map((d) => ({ name: domainName(d.name), value: d.works }))" :value-format="number" />
        </section>
        <section class="flex min-w-0 flex-col gap-3">
          <SectionHeader :title="t('world.fields')" :description="t('world.fieldsNote')" as="h2" :bordered="false" />
          <BarList :items="data.fields.slice(0, 8).map((f) => ({ name: t(fieldKey(f.name), f.name), value: f.works }))" :value-format="number">
            <template #name="{ item }"><span class="block whitespace-normal text-foreground">{{ item.name }}</span></template>
          </BarList>
        </section>
        <section class="flex min-w-0 flex-col gap-3">
          <SectionHeader :title="t('world.subfields')" :description="t('world.subfieldsNote')" as="h2" :bordered="false" />
          <BarList :items="data.subfields.slice(0, 8).map((f) => ({ name: f.name, value: f.works }))" :value-format="number">
            <template #name="{ item }"><span class="block whitespace-normal text-foreground" lang="en">{{ item.name }}</span></template>
          </BarList>
        </section>
      </div>

      <section class="flex flex-col gap-4">
        <SectionHeader :title="t('world.byTopic')" :description="`${t('world.byTopicNote')} ${t('world.ratioNote')}`" :bordered="false" />
        <ul class="grid grid-cols-1 gap-4 tablet:grid-cols-2 desktop:grid-cols-3">
          <li v-for="item in data.topics" :key="item.code">
            <Card class="flex h-full flex-col gap-3 p-5">
              <p class="flex items-center gap-2 text-heading-5 font-semibold tabular-nums">
                <span v-if="topicOf[item.code]?.area" aria-hidden="true" class="size-2.5 shrink-0 rounded-full" :style="{ backgroundColor: AREA_VAR[topicOf[item.code]!.area!] }" />
                {{ item.code }}
              </p>
              <TopicTag :code="item.code" :label="topicOf[item.code]?.label" hide-code underline size="md" />
              <p v-if="topicOf[item.code]?.area" class="text-body-sm text-muted-foreground">{{ t(`areas.${topicOf[item.code]!.area}`) }}</p>
              <div class="flex flex-wrap items-end justify-between gap-x-4 gap-y-2">
                <Sparkline :data="item.trend.map((p) => p.program)" :height="32" intent="neutral" class="w-24" :label="t('topics.shareLabel', { code: item.code, values: span(item.trend) })" />
                <p class="text-body-sm whitespace-nowrap tabular-nums">{{ span(item.trend) }}</p>
              </div>
              <dl class="mt-auto grid grid-cols-1 gap-1 text-body-sm">
                <div v-for="key in TREND_COLUMNS" :key="key" class="flex justify-between gap-3">
                  <dt class="text-muted-foreground">{{ columnName(key) }}</dt>
                  <dd class="font-medium whitespace-nowrap">{{ change(item.trend, key) }}</dd>
                </div>
              </dl>
              <p class="text-caption text-muted-foreground">
                {{ t("world.mainSubfield") }} <span lang="en">{{ item.subfields[0]?.name }}</span> ({{ number(item.subfields[0]?.works ?? 0) }}/{{ number(item.works) }})
              </p>
            </Card>
          </li>
        </ul>
      </section>

      <section class="flex flex-col gap-3">
        <SectionHeader :title="t('world.sparse')" :description="t('world.sparseNote', { threshold: number(data.sparse.threshold), window: data.sparse.window, checked: number(data.sparse.checked), n: data.sparse.works.length })" :bordered="false" />
        <ul v-if="data.sparse.works.length" class="flex flex-col">
          <li v-for="work in data.sparse.works" :key="work.id" class="flex flex-col gap-1 border-b border-border py-3 last:border-b-0">
            <RouterLink :to="to('work', { id: work.id })" lang="pt-BR" class="block rounded-sm text-body-md font-medium underline decoration-muted-foreground/60 underline-offset-4 focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none">{{ work.title }}</RouterLink>
            <p class="text-body-sm text-muted-foreground">
              {{ work.year }} · <span lang="en">{{ work.topic }}</span> · {{ t("world.worldCount", { n: number(work.world) }) }}
            </p>
          </li>
        </ul>
        <p v-else class="text-body-sm text-muted-foreground">{{ t("world.noSparse") }}</p>
      </section>
    </template>
  </article>
</template>
