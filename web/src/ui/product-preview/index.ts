export { default as ProductPreview } from "./ProductPreview.vue";

export interface ProductPreviewMetric {
  label: string;
  value: string;
  delta?: number;
}

export interface ProductPreviewItem {
  name: string;
  detail?: string;
  value: string;
  initials?: string;
}

export interface ProductPreviewNotification {
  title: string;
  description?: string;
}
