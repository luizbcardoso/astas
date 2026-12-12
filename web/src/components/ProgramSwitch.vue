<script setup lang="ts">
import { ArrowRight, Check, ChevronsUpDown } from "@lucide/vue";
import { computed } from "vue";
import type { ProgramSummary } from "@/api";
import ProgramSeal from "@/components/ProgramSeal.vue";
import { useDashboard } from "@/composables/useDashboard";
import { programArea } from "@/program";
import {
  DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger,
} from "@/ui/dropdown-menu";
import { useSidebar } from "@/ui/sidebar";

const props = defineProps<{ programs: ProgramSummary[]; section: string }>();
const { t, slug, to, text } = useDashboard();
const { setOpenMobile } = useSidebar();
const options = computed(() => props.programs.map((program) => {
  const name = text(program.name);
  return { program, slug: program.slug, acronym: program.acronym, lang: name.lang, area: programArea(name.text) };
}));
const current = computed(() => options.value.find((program) => program.slug === slug.value));
</script>

<template>
  <DropdownMenu v-if="current">
    <DropdownMenuTrigger class="flex w-full cursor-pointer select-none items-center gap-3 rounded-lg p-2 text-left outline-none transition-colors duration-75 hover:bg-obsidian-200/80 focus-visible:ring-2 focus-visible:ring-ring data-[state=open]:bg-obsidian-200/80 dark:hover:bg-secondary/60 dark:data-[state=open]:bg-secondary/60">
      <ProgramSeal :program="current.program" />
      <span class="sr-only">{{ t("programs.change") }}:</span>
      <span class="flex min-w-0 flex-1 flex-col gap-0.5 leading-tight">
        <span class="truncate text-body-sm font-semibold" :lang="current.lang">{{ current.area }}</span>
        <span class="text-xs text-muted-foreground">{{ current.acronym }}</span>
      </span>
      <ChevronsUpDown aria-hidden="true" class="size-4 shrink-0 text-muted-foreground" />
    </DropdownMenuTrigger>
    <DropdownMenuContent align="start" class="flex w-92 max-w-[calc(100vw-1.5rem)] flex-col gap-1 rounded-xl p-2">
      <DropdownMenuItem v-for="option in options" :key="option.slug" as-child>
        <RouterLink :to="to(section, { slug: option.slug })" :aria-current="option.slug === slug || undefined" class="gap-3 rounded-lg p-2" @click="setOpenMobile(false)">
          <ProgramSeal :program="option.program" />
          <span class="flex min-w-0 flex-1 flex-col gap-0.5 leading-tight">
            <span class="font-medium text-pretty" :lang="option.lang">{{ option.area }}</span>
            <span class="text-xs text-muted-foreground">{{ option.acronym }}</span>
          </span>
          <Check v-if="option.slug === slug" aria-hidden="true" class="text-popover-foreground!" />
        </RouterLink>
      </DropdownMenuItem>
      <DropdownMenuSeparator class="-mx-2 my-1" />
      <DropdownMenuItem as-child>
        <RouterLink :to="to('programs')" class="justify-between rounded-lg px-2 py-2 text-muted-foreground">{{ t("programs.all") }}<ArrowRight aria-hidden="true" /></RouterLink>
      </DropdownMenuItem>
    </DropdownMenuContent>
  </DropdownMenu>
</template>
