<script setup lang="ts">
interface Props {
  headers: string[];
  rows: (string | number)[][];
}

defineProps<Props>();
</script>

<template>
  <table class="sr-only">
    <thead>
      <tr>
        <th v-for="header in headers" :key="header" scope="col">
          {{ header }}
        </th>
      </tr>
    </thead>
    <tbody>
      <tr v-for="(row, index) in rows" :key="index">
        <td v-for="(cell, cellIndex) in row" :key="cellIndex">{{ cell }}</td>
      </tr>
    </tbody>
  </table>
</template>
