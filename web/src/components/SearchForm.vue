<script setup lang="ts">
import { Search } from "@lucide/vue";
import { ref, watch } from "vue";
import { useRouter } from "vue-router";
import { useDashboard } from "@/composables/useDashboard";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { Button } from "@/ui/button";
import { Input } from "@/ui/input";
import { Label } from "@/ui/label";

/** One box, same everywhere; results open on Trabalhos with the topics where the term appears. */
/** `label`: a visible line above the box (Início); elsewhere the label is for screen readers only. */
const props = defineProps<{ initial?: string; label?: string }>();
const { t, to } = useDashboard();
const router = useRouter();
const term = ref(props.initial ?? "");
/** FUSE's clear button is 20 px; phones lose it rather than get a target under 44 px (the field is still editable). */
const isPhone = useMediaQuery("(max-width: 767.98px)");
watch(() => props.initial, (value) => (term.value = value ?? ""));

function submit() {
  const value = String(term.value ?? "").trim().slice(0, 100);
  router.push(to("works", {}, value ? { q: value } : {}));
}
</script>

<template>
  <form role="search" class="flex w-full max-w-2xl flex-col gap-2" @submit.prevent="submit">
    <Label for="busca" :class="label ? 'text-body-md font-normal text-muted-foreground' : 'sr-only'">{{ label ?? t("search.label") }}</Label>
    <div class="flex w-full flex-col gap-2 min-[300px]:flex-row min-[300px]:items-center">
      <Input
        id="busca"
        v-model="term"
        type="search"
        class="min-w-0 flex-1"
        :placeholder="t('search.placeholder')"
        :icon-leading="Search"
        :clearable="!isPhone"
        :clear-label="t('search.clear')"
      />
      <Button type="submit" class="shrink-0">{{ t("search.submit") }}</Button>
    </div>
  </form>
</template>
