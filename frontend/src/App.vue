<script setup>
import { onMounted, onUnmounted, ref } from "vue";
import { RouterView } from "vue-router";
import AppNavbar from "./components/AppNavbar.vue";
import { getAuthState } from "./services/auth";

const authState = ref(getAuthState());

function syncAuth() {
  authState.value = getAuthState();
}

onMounted(() => {
  window.addEventListener("storage", syncAuth);
  window.addEventListener("auth-changed", syncAuth);
});

onUnmounted(() => {
  window.removeEventListener("storage", syncAuth);
  window.removeEventListener("auth-changed", syncAuth);
});
</script>

<template>
  <div>
    <AppNavbar :user="authState.user" />
    <RouterView />
  </div>
</template>

