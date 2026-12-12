<script setup lang="ts">
defineProps<{ country: "br" | "gb" }>();
</script>

<template>
  <svg v-if="country === 'br'" aria-hidden="true" viewBox="5 0 20 20" class="shrink-0 rounded-full">
    <path fill="#009440" d="M30 0H0v20h30z" />
    <path fill="#FFCB00" d="M15 4.473 22.500 10 15 15.526 7.500 10z" />
    <path fill="#FFFFFF" d="M15 13.158a3.158 3.158 0 1 0 0-6.316 3.158 3.158 0 0 0 0 6.316" />
    <path fill="#302681" d="M13.422 9.802c-.55 0-1.080.084-1.578.239a3.158 3.158 0 0 0 5.743 1.770 5.320 5.320 0 0 0-4.165-2.009m4.677.803a3.158 3.158 0 0 0-6-1.852 6.500 6.500 0 0 1 6 1.852" />
  </svg>
  <svg v-else aria-hidden="true" viewBox="5 0 20 20" class="shrink-0 rounded-full">
    <path fill="#F0F0F0" d="M0 0h30v20H0z" />
    <path fill="#0052B4" d="M23.074 13.478 30 17.326v-3.848zM26.874 20l-8.612-4.785V20zM5.293 13.478 0 16.419v-2.941zM11.740 14.307V20H1.494zM6.927 6.522 0 2.673v3.849zM3.127 0l8.612 4.785V0zM24.707 6.522 30 3.581v2.941zM18.262 5.692V0h10.245z" />
    <path fill="#D80027" d="M16.875 0h-3.750v8.125H0v3.750h13.125V20h3.750v-8.125H30v-3.750H16.875zM18.262 13.478 30 20v-1.845l-8.419-4.677zM8.420 13.478 0 18.155V20l11.739-6.522zM11.739 6.522 0 0v1.844l8.420 4.678zM21.581 6.522 30 1.844V0L18.262 6.522z" />
  </svg>
</template>
