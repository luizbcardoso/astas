import type { Component } from "vue";

export interface NavGroup { label?: string; items: { label: string; href: string; icon: Component; active: boolean }[] }
export const HOVER = "hover:bg-obsidian-200/80 dark:hover:bg-secondary/60";
