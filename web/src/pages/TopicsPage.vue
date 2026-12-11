<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { api, type Area } from "@/api";
import { AREA_VAR } from "@/areas";
import AreaLegend from "@/components/AreaLegend.vue";
import PageState from "@/components/PageState.vue";
import WorkItem from "@/components/WorkItem.vue";
import WorkMap from "@/components/WorkMap.vue";
import SearchForm from "@/components/SearchForm.vue";
import TopicCard from "@/components/TopicCard.vue";
import TopicTag from "@/components/TopicTag.vue";
import { useDashboard } from "@/composables/useDashboard";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { useResource } from "@/composables/useResource";
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/ui/accordion";
import { Button } from "@/ui/button";
import { PageHeader } from "@/ui/page-header";
import { Pagination } from "@/ui/pagination";
import { SectionHeader } from "@/ui/section-header";
import { Select } from "@/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/ui/table";
import { ToggleGroup, ToggleGroupItem } from "@/ui/toggle";

const { t, slug, to, text, number, percent } = useDashboard();
const { data, state, reload } = useResource(slug, () => api.topics(slug.value));

const area = ref<string>("all");
const areas = computed(() => [...new Set((data.value?.topics ?? []).map((topic) => topic.area).filter(Boolean))] as Area[]);
const shown = computed(() => (data.value?.topics ?? []).filter((topic) => area.value === "all" || topic.area === area.value));
const isPhone = useMediaQuery("(max-width: 767.98px)");
/** The chosen area must read as chosen without colour alone: a border in the primary text colour and the weight. */
const PRESSED = "data-[state=on]:border-primary-text data-[state=on]:font-semibold";

/** Choosing a topic highlights its points on the map and lists its works below. */
const map = useResource(slug, () => api.map(slug.value));
const picked = ref("all");
const chosen = computed(() => (picked.value === "all" ? "" : picked.value));
const listPage = ref(1);
watch(chosen, () => (listPage.value = 1));
const chosenTopic = computed(() => data.value?.topics.find((topic) => topic.code === chosen.value));
const list = useResource(() => [slug.value, chosen.value, listPage.value], () =>
  chosen.value ? api.topic(slug.value, chosen.value, listPage.value) : Promise.resolve(undefined));
const topicOptions = computed(() => [
  { value: "all", label: t("topics.mapNone") },
  ...[...(data.value?.topics ?? [])].sort((a, b) => a.code.localeCompare(b.code))
    .map((topic) => ({ value: topic.code, label: `${topic.code} · ${text(topic.label).text}` })),
]);
const mapLabel = computed(() => t("topics.mapLabel", { n: number(map.data.value?.points.length ?? 0) }));
</script>

<template>
  <article class="flex flex-col gap-10">
    <PageHeader :title="t('pages.topics')" :description="t('topics.lead')" :bordered="false" />

    <SearchForm />

    <PageState :state="state" @retry="reload" />
    <template v-if="state === 'ready' && data">
      <section class="flex flex-col gap-4">
        <SectionHeader :title="t('topics.count', { n: data.topics.length })" :description="`${t('topics.labelsNote')} ${t('topics.cardsNote', { first: data.periods[0], last: data.periods[data.periods.length - 1] })}`" :bordered="false">
          <ToggleGroup v-model="area" type="single" variant="outline" size="sm" :aria-label="t('topics.areaFilter')" class="flex-wrap justify-start">
            <ToggleGroupItem value="all" :class="PRESSED">{{ t("topics.allAreas") }}</ToggleGroupItem>
            <ToggleGroupItem v-for="key in areas" :key="key" :value="key" :class="PRESSED">
              <span aria-hidden="true" class="size-2.5 rounded-full" :style="{ backgroundColor: AREA_VAR[key] }" />{{ t(`areas.${key}`) }}
            </ToggleGroupItem>
          </ToggleGroup>
        </SectionHeader>
        <ul class="grid grid-cols-1 gap-4 tablet:grid-cols-2 desktop:grid-cols-3">
          <li v-for="topic in shown" :key="topic.code">
            <TopicCard :topic="topic" show-area />
          </li>
        </ul>
      </section>

      <section id="map" class="flex flex-col gap-4">
        <SectionHeader :title="t('topics.map')" :description="t(isPhone ? 'topics.mapNotePhone' : 'topics.mapNote')" :bordered="false" />
        <Select id="mapa-topico" v-model="picked" :options="topicOptions" :label="t('topics.mapChoose')" class="w-full max-w-md" />
        <template v-if="map.state.value === 'ready' && map.data.value">
          <WorkMap :points="map.data.value.points" :chosen="chosen" :label="mapLabel" :height="isPhone ? 260 : 420" />
          <AreaLegend :areas="map.data.value.points.map((point) => point.area)" />
          <p class="text-body-sm text-muted-foreground">
            {{ t("topics.mapCount", { shown: number(map.data.value.points.length), total: number(map.data.value.works) }) }}
          </p>
        </template>
        <PageState v-else :state="map.state.value" @retry="map.reload" />

        <div v-if="chosen && list.data.value" id="lista-mapa" class="flex flex-col gap-2" aria-live="polite">
          <h3 class="text-body-md font-semibold">{{ t("topics.mapList", { code: chosen, n: list.data.value.total }) }}<template v-if="chosenTopic"> · <span :lang="text(chosenTopic.label).lang">{{ text(chosenTopic.label).text }}</span></template></h3>
          <ul>
            <WorkItem v-for="work in list.data.value.items" :key="work.id" :work="work" hide-topic />
          </ul>
          <Pagination v-if="list.data.value.total > list.data.value.page_size" v-model="listPage" :total="list.data.value.total" :items-per-page="list.data.value.page_size" variant="spread" />
          <Button v-if="chosenTopic" as-child variant="link" class="self-start px-0">
            <RouterLink :to="to('topic', { code: chosen })">{{ t("topics.openTopic", { code: chosen }) }}</RouterLink>
          </Button>
        </div>
      </section>

      <section class="flex flex-col gap-4">
        <SectionHeader :title="t('topics.matrix')" :description="t('topics.matrixNote')" :bordered="false" />
        <Accordion v-if="isPhone" type="multiple" class="w-full">
          <AccordionItem v-for="topic in data.topics" :key="topic.code" :value="topic.code">
            <AccordionTrigger class="text-left">
              <TopicTag :code="topic.code" :label="topic.label" :area="topic.area" plain />
            </AccordionTrigger>
            <AccordionContent>
              <dl class="grid grid-cols-1 gap-1 text-body-sm min-[320px]:grid-cols-3">
                <div v-for="cell in topic.periods" :key="cell.period" class="flex justify-between gap-2 min-[320px]:flex-col min-[320px]:justify-start">
                  <dt class="text-muted-foreground tabular-nums">{{ cell.period }}</dt>
                  <dd class="tabular-nums">{{ number(cell.works) }} <span class="text-muted-foreground">({{ percent(cell.share) }})</span></dd>
                </div>
              </dl>
            </AccordionContent>
          </AccordionItem>
        </Accordion>
        <div v-else class="overflow-x-auto">
          <Table class="min-w-[36rem]">
            <TableHeader>
              <TableRow>
                <TableHead scope="col">{{ t("topics.topic") }}</TableHead>
                <TableHead v-for="period in data.periods" :key="period" scope="col" class="text-right tabular-nums">{{ period }}</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              <TableRow v-for="topic in data.topics" :key="topic.code">
                <TableHead scope="row" class="py-2 font-normal whitespace-normal"><TopicTag :code="topic.code" :label="topic.label" :area="topic.area" underline /></TableHead>
                <TableCell v-for="cell in topic.periods" :key="cell.period" class="text-right tabular-nums">
                  {{ number(cell.works) }} <span class="text-muted-foreground">({{ percent(cell.share) }})</span>
                </TableCell>
              </TableRow>
            </TableBody>
          </Table>
        </div>
      </section>
    </template>
  </article>
</template>
