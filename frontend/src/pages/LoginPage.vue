<script setup>
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import AlertBox from "../components/AlertBox.vue";
import api, { getErrorMessage } from "../services/api";
import { roleHome, saveAuth } from "../services/auth";
import { cleanText, findFirstError, validatePassword, validateUsername } from "../services/validation";

const router = useRouter();
const loading = ref(false);
const message = ref("");
const form = reactive({
  username: "",
  password: ""
});

async function login() {
  const validationError = findFirstError([
    validateUsername(form.username),
    validatePassword(form.password)
  ]);

  if (validationError) {
    message.value = validationError;
    return;
  }

  loading.value = true;
  message.value = "";

  try {
    const response = await api.post("/api/auth/login", {
      username: cleanText(form.username).toLowerCase(),
      password: cleanText(form.password)
    });
    saveAuth({
      token: response.data.token,
      user: response.data.user
    });
    router.push(roleHome(response.data.user.role));
  } catch (error) {
    message.value = getErrorMessage(error);
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <section class="page-shell">
    <div class="container">
      <div class="row g-4 align-items-center justify-content-center">
        

        <div class="col-lg-5">
          <div class="brand-card p-4">
            <h2 class="section-title h4 mb-3">Sign In</h2>
            <AlertBox :message="message" type="danger" />

            <form @submit.prevent="login">
              <div class="mb-3">
                <label class="form-label">Username</label>
                <input
                  v-model="form.username"
                  class="form-control"
                  required
                  minlength="4"
                  maxlength="30"
                  pattern="[A-Za-z][A-Za-z0-9_.]*"
                  title="Start with a letter and use only letters, numbers, dots, or underscores."
                />
              </div>

              <div class="mb-3">
                <label class="form-label">Password</label>
                <input
                  v-model="form.password"
                  type="password"
                  class="form-control"
                  required
                  minlength="6"
                  title="Use at least 6 characters with one letter and one number."
                />
              </div>

              <button class="btn btn-primary w-100" :disabled="loading">
                {{ loading ? "Logging in..." : "Login" }}
              </button>
            </form>

            <div class="mt-4 small text-muted">
              Don't have an account? <a href="/register">Register here</a>.
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
