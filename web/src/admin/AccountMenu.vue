<script setup lang="ts">
import { ChevronsUpDown, CircleUserRound, LogOut } from "@lucide/vue";
import { computed } from "vue";
import { useI18n } from "vue-i18n";
import RoundFlag from "@/components/RoundFlag.vue";
import { useLanguage } from "@/composables/useLanguage";
import { HOVER } from "@/layouts/shell";
import { DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuSeparator, DropdownMenuTrigger } from "@/ui/dropdown-menu";
import { SidebarMenu, SidebarMenuButton, SidebarMenuItem } from "@/ui/sidebar";

defineProps<{ email: string }>();
defineEmits<{ logout: [] }>();
const { t } = useI18n();
const { options, language } = useLanguage();
const others = computed(() => options.value.filter((option) => option.value !== language.value));
</script>

<template>
  <SidebarMenu>
    <SidebarMenuItem>
      <DropdownMenu>
        <DropdownMenuTrigger as-child>
          <SidebarMenuButton :class="HOVER">
            <CircleUserRound />
            <span class="min-w-0 flex-1 truncate" :title="email">{{ email }}</span>
            <ChevronsUpDown class="size-4!" />
          </SidebarMenuButton>
        </DropdownMenuTrigger>
        <DropdownMenuContent side="top" class="w-(--reka-dropdown-menu-trigger-width)">
          <DropdownMenuItem v-for="option in others" :key="option.value" class="gap-3 py-2" :lang="option.value" @select="language = option.value">
            <RoundFlag :country="option.country" class="size-4" />{{ option.label }}
          </DropdownMenuItem>
          <DropdownMenuSeparator />
          <DropdownMenuItem class="gap-3 py-2" @select="$emit('logout')"><LogOut />{{ t("admin.logout") }}</DropdownMenuItem>
        </DropdownMenuContent>
      </DropdownMenu>
    </SidebarMenuItem>
  </SidebarMenu>
</template>
