<script setup lang="ts">
import { House } from "@lucide/vue";
import { useDashboard } from "@/composables/useDashboard";
import { Breadcrumb, BreadcrumbItem, BreadcrumbLink, BreadcrumbList, BreadcrumbPage, BreadcrumbSeparator } from "@/ui/breadcrumb";

defineProps<{ current: string; parent?: "topics" | "works"; lang?: string }>();
const { t, to } = useDashboard();
</script>

<template>
  <Breadcrumb>
    <BreadcrumbList>
      <template v-for="name in ['home', parent]" :key="name">
        <template v-if="name">
          <BreadcrumbItem>
            <BreadcrumbLink as-child><RouterLink :to="to(name)" class="inline-flex min-h-6 items-center gap-1.5"><House v-if="name === 'home'" aria-hidden="true" class="size-4" />{{ t(`nav.${name}`) }}</RouterLink></BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbSeparator />
        </template>
      </template>
      <BreadcrumbItem class="min-w-0"><BreadcrumbPage class="block max-w-[32ch] truncate" :lang="lang">{{ current }}</BreadcrumbPage></BreadcrumbItem>
    </BreadcrumbList>
  </Breadcrumb>
</template>
