<script setup lang="ts">
import { useSidebar } from "@/ui/sidebar";

/** FUSE App Shell renders its links with an `href`; this hands it to the router and closes the phone drawer. */
defineProps<{ href: string }>();
const { setOpenMobile } = useSidebar();
</script>

<template>
  <RouterLink :to="href" @click="setOpenMobile(false)"><slot /></RouterLink>
</template>
