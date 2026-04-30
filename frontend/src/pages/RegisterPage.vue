<script setup>
import { reactive, ref } from "vue";
import { useRouter } from "vue-router";
import AlertBox from "../components/AlertBox.vue";
import api, { getErrorMessage } from "../services/api";
import {
  cleanText,
  findFirstError,
  normalizePhone,
  validateAge,
  validateEmail,
  validateFullName,
  validateGender,
  validatePassword,
  validatePhone,
  validateTextLength,
  validateUsername
} from "../services/validation";

const router = useRouter();
const loading = ref(false);
const message = ref("");
const messageType = ref("success");
const form = reactive({
  full_name: "",
  username: "",
  password: "",
  email: "",
  phone: "",
  age: "",
  gender: "",
  address: ""
});

async function registerPatient() {
  const validationError = findFirstError([
    validateFullName(form.full_name),
    validateUsername(form.username),
    validatePassword(form.password),
    validateEmail(form.email),
    validatePhone(form.phone),
    validateAge(form.age),
    validateGender(form.gender),
    validateTextLength("Address", form.address, 250)
  ]);

  if (validationError) {
    messageType.value = "danger";
    message.value = validationError;
    return;
  }

  loading.value = true;
  message.value = "";

  try {
    await api.post("/api/auth/register", {
      full_name: cleanText(form.full_name),
      username: cleanText(form.username).toLowerCase(),
      password: cleanText(form.password),
      email: cleanText(form.email).toLowerCase(),
      phone: normalizePhone(form.phone),
      age: cleanText(form.age),
      gender: cleanText(form.gender),
      address: cleanText(form.address)
    });
    messageType.value = "success";
    message.value = "Registration successful. Redirecting to login...";
    setTimeout(() => router.push("/login"), 1000);
  } catch (error) {
    messageType.value = "danger";
    message.value = getErrorMessage(error);
  } finally {
    loading.value = false;
  }
}
</script>

<template>
  <section class="page-shell">
    <div class="container">
      <div class="row justify-content-center">
        <div class="col-xl-8">
          <div class="brand-card p-4 p-lg-5">
            <div class="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-4">
              <div>
                <span class="brand-pill mb-2">Patient Registration</span>
                <h1 class="section-title h3 mb-0">Create a patient account</h1>
              </div>
              <RouterLink to="/login" class="btn btn-outline-primary">Back to Login</RouterLink>
            </div>

            <AlertBox :message="message" :type="messageType" />

            <form @submit.prevent="registerPatient">
              <div class="row g-3">
                <div class="col-md-6">
                  <label class="form-label">Full Name</label>
                  <input
                    v-model="form.full_name"
                    class="form-control"
                    required
                    minlength="3"
                    maxlength="120"
                    pattern="[A-Za-z][A-Za-z\s.'-]*"
                    title="Use letters, spaces, apostrophes, dots, or hyphens only."
                  />
                  <small class="text-muted">Use letters only. Numbers are not allowed in names.</small>
                </div>
                <div class="col-md-6">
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
                <div class="col-md-6">
                  <label class="form-label">Password</label>
                  <input
                    v-model="form.password"
                    type="password"
                    class="form-control"
                    required
                    minlength="6"
                    title="Use at least 6 characters with one letter and one number."
                  />
                  <small class="text-muted">Minimum 6 characters with at least one letter and one number.</small>
                </div>
                <div class="col-md-6">
                  <label class="form-label">Email</label>
                  <input v-model="form.email" type="email" class="form-control" />
                </div>
                <div class="col-md-6">
                  <label class="form-label">Phone</label>
                  <input
                    v-model="form.phone"
                    class="form-control"
                    inputmode="numeric"
                    pattern="[0-9\s()+-]{10,20}"
                    title="Enter a valid phone number with 10 to 15 digits."
                  />
                </div>
                <div class="col-md-3">
                  <label class="form-label">Age</label>
                  <input v-model="form.age" type="number" class="form-control" min="0" max="120" />
                </div>
                <div class="col-md-3">
                  <label class="form-label">Gender</label>
                  <select v-model="form.gender" class="form-select">
                    <option value="">Select</option>
                    <option>Male</option>
                    <option>Female</option>
                    <option>Other</option>
                  </select>
                </div>
                <div class="col-12">
                  <label class="form-label">Address</label>
                  <textarea v-model="form.address" class="form-control" rows="3" maxlength="250"></textarea>
                </div>
              </div>

              <button class="btn btn-primary mt-4" :disabled="loading">
                {{ loading ? "Creating account..." : "Register Patient" }}
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
