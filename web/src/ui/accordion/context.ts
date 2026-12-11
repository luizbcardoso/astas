import {
  computed,
  inject,
  provide,
  type ComputedRef,
  type InjectionKey,
} from "vue";

export type AccordionVariant = "default" | "separated";

const ACCORDION_VARIANT_KEY: InjectionKey<ComputedRef<AccordionVariant>> =
  Symbol("fuse-accordion-variant");

export function provideAccordionVariant(
  variant: ComputedRef<AccordionVariant>,
) {
  provide(ACCORDION_VARIANT_KEY, variant);
}

export function useAccordionVariant(): ComputedRef<AccordionVariant> {
  return inject(
    ACCORDION_VARIANT_KEY,
    computed(() => "default" as AccordionVariant),
  );
}
