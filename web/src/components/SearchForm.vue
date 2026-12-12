<script setup lang="ts">
import { Search } from "@lucide/vue";
import { ref, watch } from "vue";
import { useRouter } from "vue-router";
import { useDashboard } from "@/composables/useDashboard";
import { useMediaQuery } from "@/composables/useMediaQuery";
import { Button } from "@/ui/button";
import { Input } from "@/ui/input";
import { Label } from "@/ui/label";

const props = defineProps<{ initial?: string; label?: string }>();
const { t, to } = useDashboard();
const router = useRouter();
const term = ref(props.initial ?? "");
const isPhone = useMediaQuery("(max-width: 767.98px)");
watch(() => props.initial, (value) => (term.value = value ?? ""));

function submit() {
  const value = String(term.value ?? "").trim().slice(0, 100);
  router.push(to("works", {}, value ? { q: value } : {}));
}

const BANNER = "[&>div]:h-13 [&>div]:rounded-xl [&>div]:border-transparent [&>div]:bg-white [&>div]:text-body-md [&>div]:text-obsidian-900 [&>div]:focus-within:border-transparent [&>div]:focus-within:ring-4 [&>div]:focus-within:ring-white/35 [&_input]:placeholder:text-obsidian-600";
</script>

<template>
  <form role="search" class="flex w-full max-w-2xl flex-col gap-2" @submit.prevent="submit">
    <Label for="busca" :class="label ? 'text-body-md font-normal text-inherit' : 'sr-only'">{{ label ?? t("search.label") }}</Label>
    <div class="flex w-full flex-col gap-2 min-[300px]:flex-row min-[300px]:items-center">
      <Input
        id="busca"
        v-model="term"
        type="search"
        class="min-w-0 flex-1 [&_input]:text-ellipsis md:[&_input::-webkit-search-cancel-button]:hidden"
        :class="label && BANNER"
        :placeholder="t('search.placeholder')"
        :icon-leading="Search"
        :clearable="!isPhone"
        :clear-label="t('search.clear')"
      >
        <template v-if="label" #suffix>
          <Button type="submit" class="m-1.5 h-auto shrink-0 rounded-lg bg-(--banner) px-4 text-white tablet:px-5 hover:bg-[color-mix(in_oklab,var(--banner)_85%,black)] active:bg-[color-mix(in_oklab,var(--banner)_70%,black)] focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-inset">{{ t("search.submit") }}</Button>
        </template>
      </Input>
      <Button v-if="!label" type="submit" class="shrink-0">{{ t("search.submit") }}</Button>
    </div>
  </form>
</template>
