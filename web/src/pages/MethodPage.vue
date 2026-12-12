<script setup lang="ts">
import { PageHeader } from "@/ui/page-header";
import { SectionHeader } from "@/ui/section-header";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { api } from "@/api";
import MethodScene, { type Scene } from "@/components/MethodScene.vue";
import PageCrumbs from "@/components/PageCrumbs.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useResource } from "@/composables/useResource";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/ui/accordion";
import { Badge } from "@/ui/badge";

const { tm, rt, te } = useI18n();
const { t, slug, language } = useDashboard();
const scenes: Scene[] = ["collect", "read", "group", "compare"];
const marks = [{ key: "generated", label: "topics.ai" }, { key: "translated", label: "works.aiTranslation" }];
const limits = ["automatic", "world", "sdgs", "repository"];
const questions = ["name", "sdgs", "privacy", "credits"];
const { data } = useResource(slug, () => api.method(slug.value));
const metrics = computed(() => Object.entries(data.value?.metrics ?? {}).map(([name, value]) => {
  const from = name === "npmi" ? -1 : 0;
  const at = (point: number) => ((point - from) / (1 - from)) * 100;
  return {
    name,
    value: name === "coverage"
      ? (value * 100).toLocaleString(language.value, { maximumFractionDigits: 0 }) + "%"
      : value.toLocaleString(language.value, { minimumFractionDigits: 2, maximumFractionDigits: 2 }),
    bar: { left: `${at(Math.min(0, value))}%`, width: `${Math.abs(at(value) - at(0))}%` },
  };
}));
const methodName = computed(() => {
  const model = data.value?.model;
  const key = model?.method === "bertopic" ? `bertopic_${model.clustering}` : model?.method ?? "";
  return te(`method.methodNames.${key}`) ? t(`method.methodNames.${key}`) : model?.method ?? "—";
});
const text = computed(() => (data.value?.model.text ? t(`method.texts.${data.value.model.text}`) : "—"));
</script>

<template>
  <article class="flex flex-col gap-14 desktop:[&>section]:grid-cols-[minmax(0,1fr)_minmax(0,2fr)] [&>section]:grid [&>section]:gap-x-12 [&>section]:gap-y-6">
    <PageHeader :title="t('pages.method')" :description="t('method.lead')">
      <template #breadcrumb><PageCrumbs :current="t('nav.method')" /></template>
    </PageHeader>

    <ol class="grid gap-y-10 min-[640px]:grid-cols-2 desktop:grid-cols-4">
      <li v-for="(scene, index) in scenes" :key="scene" class="group">
        <MethodScene
          :scene="scene"
          class="rounded-xl min-[640px]:rounded-none min-[640px]:group-odd:rounded-l-xl min-[640px]:group-even:rounded-r-xl desktop:rounded-none! desktop:group-first:rounded-l-xl! desktop:group-last:rounded-r-xl!"
        />
        <div class="flex flex-col gap-2 pt-5 min-[640px]:pr-8">
          <h2 class="text-body-lg font-semibold">{{ index + 1 }}. {{ t(`method.steps.${scene}.title`) }}</h2>
          <p class="text-body-md text-muted-foreground">{{ t(`method.steps.${scene}.text`) }}</p>
        </div>
      </li>
    </ol>

    <section v-if="data">
      <div class="flex flex-col gap-3">
        <SectionHeader :title="t('method.quality.title')" :bordered="false" />
        <p class="text-body-md text-muted-foreground">{{ t("method.quality.note") }}</p>
        <i18n-t keypath="method.versionModel" tag="p" scope="global" class="text-body-md text-muted-foreground">
          <template #method>{{ methodName }}</template>
          <template #topics>{{ data.model.topics }}</template>
          <template #text>{{ text }}</template>
        </i18n-t>
      </div>
      <dl class="divide-y divide-border">
        <div v-for="metric in metrics" :key="metric.name" class="grid gap-x-6 gap-y-3 py-5 first:pt-0 last:pb-0 tablet:grid-cols-[8rem_minmax(0,1fr)]">
          <dt class="flex flex-col tablet:col-start-2">
            <span class="text-body-md font-semibold">{{ t(`method.meanings.${metric.name}`) }}</span>
            <span class="text-body-sm text-muted-foreground">{{ t(`method.metricNames.${metric.name}`) }}</span>
          </dt>
          <dd class="text-4xl font-semibold tabular-nums tablet:col-start-1 tablet:row-span-2 tablet:row-start-1">{{ metric.value }}</dd>
          <dd class="flex flex-col gap-1.5 tablet:col-start-2">
            <span aria-hidden="true" class="relative h-2.5 overflow-hidden rounded-full bg-foreground/10"><span class="absolute inset-y-0 bg-primary" :style="metric.bar" /></span>
            <span class="flex justify-between gap-4 text-body-sm text-muted-foreground">
              <span>{{ t(`method.ends.${metric.name}.low`) }}</span><span class="text-right">{{ t(`method.ends.${metric.name}.high`) }}</span>
            </span>
          </dd>
        </div>
      </dl>
    </section>

    <section>
      <SectionHeader :title="t('method.marks.title')" :description="t('method.marks.note')" :bordered="false" />
      <dl class="divide-y divide-border">
        <div v-for="mark in marks" :key="mark.key" class="grid items-start gap-x-6 gap-y-2 py-5 first:pt-0 last:pb-0 tablet:grid-cols-[8rem_minmax(0,1fr)]">
          <dt><Badge variant="soft" intent="neutral">{{ t(mark.label) }}</Badge></dt>
          <dd class="text-body-md">{{ t(`method.marks.${mark.key}`) }}</dd>
        </div>
      </dl>
    </section>

    <section>
      <SectionHeader :title="t('method.limits.title')" :bordered="false" />
      <ul class="grid gap-x-10 gap-y-8 tablet:grid-cols-2">
        <li v-for="limit in limits" :key="limit" class="flex flex-col gap-1.5">
          <h3 class="text-body-md font-semibold">{{ t(`method.limits.${limit}.title`) }}</h3>
          <p class="text-body-md text-muted-foreground">{{ t(`method.limits.${limit}.text`) }}</p>
        </li>
      </ul>
    </section>

    <section>
      <SectionHeader :title="t('method.about')" :bordered="false" />
      <Accordion type="multiple" class="w-full">
        <AccordionItem v-for="key in questions" :key="key" :value="key">
          <AccordionTrigger class="text-left">{{ t(`method.${key}.q`) }}</AccordionTrigger>
          <AccordionContent>
            <p v-for="(line, index) in tm(`method.${key}.a`)" :key="index" class="mb-3 text-body-md last:mb-0">{{ rt(line) }}</p>
          </AccordionContent>
        </AccordionItem>
      </Accordion>
    </section>
  </article>
</template>
