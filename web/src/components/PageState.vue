<script setup lang="ts">
import { RotateCw } from "@lucide/vue";
import BrokenMolecule from "@/components/BrokenMolecule.vue";
import { useDashboard } from "@/composables/useDashboard";
import type { LoadState } from "@/composables/useResource";
import { Button } from "@/ui/button";
import { Skeleton } from "@/ui/skeleton";

defineProps<{ state: LoadState }>();
const emit = defineEmits<{ retry: [] }>();
const { t, to } = useDashboard();
</script>

<template>
  <div v-if="state === 'loading'" class="flex flex-col gap-4" aria-busy="true">
    <Skeleton class="h-9 w-2/3" />
    <Skeleton class="h-28 w-full" />
    <Skeleton class="h-28 w-full" />
  </div>
  <div v-else-if="state !== 'ready'" role="alert" class="flex min-h-[60svh] flex-col items-center justify-center gap-6 text-center">
    <BrokenMolecule :missing="state === 'missing'" class="size-44 tablet:size-56" />
    <div class="flex max-w-md flex-col gap-2">
      <h2 class="text-heading-5 font-semibold text-balance tablet:text-heading-4">{{ t(state === "missing" ? "errors.notFoundTitle" : "errors.loadTitle") }}</h2>
      <p class="text-body-md text-pretty text-muted-foreground">{{ t(state === "missing" ? "errors.missingDescription" : "errors.loadDescription") }}</p>
    </div>
    <Button v-if="state === 'missing'" as-child size="lg"><RouterLink :to="to('home')">{{ t("errors.programHome") }}</RouterLink></Button>
    <Button v-else size="lg" :icon-leading="RotateCw" @click="emit('retry')">{{ t("errors.retry") }}</Button>
  </div>
</template>
