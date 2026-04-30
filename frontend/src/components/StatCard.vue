<script setup>
defineProps({
  label: {
    type: String,
    required: true
  },
  value: {
    type: [String, Number],
    required: true
  },
  tone: {
    type: String,
    default: "primary"
  }
});
</script>

<template>
  <div class="panel-card h-100 p-3">
    <div class="mini-label mb-2">{{ label }}</div>
    <div class="display-6 fw-bold" :class="`text-${tone}`">{{ value }}</div>
  </div>
</template>
