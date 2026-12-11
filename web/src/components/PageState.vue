<script setup lang="ts">
import { useI18n } from "vue-i18n";
import type { LoadState } from "@/composables/useResource";
import { SOFT_DARK } from "@/notice";
import { Alert } from "@/ui/alert";
import { Button } from "@/ui/button";
import { EmptyState } from "@/ui/empty-state";
import { Skeleton } from "@/ui/skeleton";

defineProps<{ state: LoadState }>();
const emit = defineEmits<{ retry: [] }>();
const { t } = useI18n();
</script>

<template>
  <div v-if="state === 'loading'" class="flex flex-col gap-4" aria-busy="true">
    <Skeleton class="h-9 w-2/3" />
    <Skeleton class="h-28 w-full" />
    <Skeleton class="h-28 w-full" />
  </div>
  <Alert v-else-if="state === 'error'" variant="soft" intent="danger" :class="SOFT_DARK.danger" role="alert">
    {{ t("errors.load") }}
    <Button variant="link" size="sm" @click="emit('retry')">{{ t("errors.retry") }}</Button>
  </Alert>
  <EmptyState v-else-if="state === 'missing'" :title="t('errors.notFoundTitle')" :description="t('errors.notFoundDescription')" />
</template>
