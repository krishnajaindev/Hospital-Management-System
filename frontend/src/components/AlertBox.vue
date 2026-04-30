<script setup>
defineProps({
  message: {
    type: String,
    default: ""
  },
  type: {
    type: String,
    default: "info"
  }
});
</script>

<template>
  <div v-if="message" class="alert mb-3" :class="`alert-${type}`">
    {{ message }}
  </div>
</template>

