import pluginVue from "eslint-plugin-vue";
import { vueTsConfigs, withVueTs } from "@vue/eslint-config-typescript";

export default withVueTs(
  {
    name: "astas/ignores",
    // FUSE code is copied by its CLI and kept as shipped: not ours to lint or change.
    ignores: [
      "dist/**",
      "test-results/**",
      "playwright-report/**",
      "src/ui/**",
      "src/charts/**",
      "src/lib/**",
      "src/composables/useColorMode.ts",
      "src/composables/useMediaQuery.ts",
    ],
  },
  pluginVue.configs["flat/recommended"],
  vueTsConfigs.recommended,
  {
    name: "astas/rules",
    rules: {
      "vue/multi-word-component-names": "off",
      "vue/max-attributes-per-line": "off",
      "vue/singleline-html-element-content-newline": "off",
      "vue/html-self-closing": "off",
    },
  },
);
