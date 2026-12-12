<script setup lang="ts">
import { PageHeader } from "@/ui/page-header";
import { SectionHeader } from "@/ui/section-header";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import { api } from "@/api";
import PageCrumbs from "@/components/PageCrumbs.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useResource } from "@/composables/useResource";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/ui/accordion";
import { DescriptionDetails, DescriptionItem, DescriptionList, DescriptionTerm } from "@/ui/description-list";

const { tm, rt, te } = useI18n();
const { t, slug, language } = useDashboard();
const questions = ["name", "sdgs", "data", "topics", "metrics", "labels", "world", "sdgTags", "limits", "privacy", "credits"] as const;
const { data } = useResource(slug, () => api.method(slug.value));
const metric = (name: string, value: number) =>
  name === "coverage"
    ? (value * 100).toLocaleString(language.value, { maximumFractionDigits: 0 }) + "%"
    : value.toLocaleString(language.value, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const methodName = computed(() => {
  const model = data.value?.model;
  const key = model?.method === "bertopic" ? `bertopic_${model.clustering}` : model?.method ?? "";
  return te(`method.methodNames.${key}`) ? t(`method.methodNames.${key}`) : model?.method ?? "—";
});
const text = computed(() => (data.value?.model.text ? t(`method.texts.${data.value.model.text}`) : "—"));
</script>

<template>
  <article class="flex flex-col gap-8 [&>*:not(:first-child)]:max-w-prose">
    <PageHeader :title="t('pages.method')" :description="t('method.lead')">
      <template #breadcrumb><PageCrumbs :current="t('nav.method')" /></template>
    </PageHeader>
    <Accordion type="multiple" class="w-full">
      <AccordionItem v-for="key in questions" :key="key" :value="key">
        <AccordionTrigger class="text-left">{{ t(`method.${key}.q`) }}</AccordionTrigger>
        <AccordionContent>
          <p v-for="(line, index) in tm(`method.${key}.a`)" :key="index" class="mb-3 text-body-md last:mb-0">{{ rt(line) }}</p>
        </AccordionContent>
      </AccordionItem>
    </Accordion>
    <section v-if="data" class="flex flex-col gap-3">
      <SectionHeader :title="t('method.version')" :bordered="false" />
      <i18n-t keypath="method.versionModel" tag="p" class="text-body-md">
        <template #method>{{ methodName }}</template>
        <template #topics>{{ data.model.topics }}</template>
        <template #text>{{ text }}</template>
      </i18n-t>
      <DescriptionList>
        <DescriptionItem v-for="(value, name) in data.metrics" :key="name">
          <DescriptionTerm>{{ t(`method.metricNames.${name}`) }}</DescriptionTerm>
          <DescriptionDetails class="flex flex-col tabular-nums">
            <span class="text-heading-6 font-semibold text-foreground">{{ metric(String(name), value) }}</span>
            <span class="text-caption text-muted-foreground">{{ t(`method.scales.${name}`) }}</span>
          </DescriptionDetails>
        </DescriptionItem>
      </DescriptionList>
    </section>
  </article>
</template>
