<script setup>
import { onMounted, reactive, ref } from "vue";
import AlertBox from "../components/AlertBox.vue";
import api, { getErrorMessage } from "../services/api";
import { updateUser } from "../services/auth";
import {
  cleanText,
  findFirstError,
  normalizePhone,
  validateAge,
  validateEmail,
  validateFullName,
  validateGender,
  validatePhone,
  validateTextLength
} from "../services/validation";

const alertMessage = ref("");
const alertType = ref("success");
const profile = ref(null);
const loading = ref(false);

const profileForm = reactive({
  full_name: "",
  email: "",
  phone: "",
  age: "",
  gender: "",
  address: ""
});

function showMessage(message, type = "success") {
  alertMessage.value = message;
  alertType.value = type;
}

function fillForm(data) {
  profileForm.full_name = data.full_name || "";
  profileForm.email = data.email || "";
  profileForm.phone = data.phone || "";
  profileForm.age = data.age ?? "";
  profileForm.gender = data.gender || "";
  profileForm.address = data.address || "";
}

async function loadProfile() {
  loading.value = true;

  try {
    const response = await api.get("/api/patient/dashboard");
    profile.value = response.data.profile;
    fillForm(response.data.profile);
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  } finally {
    loading.value = false;
  }
}

async function saveProfile() {
  const validationError = findFirstError([
    validateFullName(profileForm.full_name),
    validateEmail(profileForm.email),
    validatePhone(profileForm.phone),
    validateAge(profileForm.age),
    validateGender(profileForm.gender),
    validateTextLength("Address", profileForm.address, 250)
  ]);

  if (validationError) {
    showMessage(validationError, "danger");
    return;
  }

  loading.value = true;

  try {
    const response = await api.put("/api/patient/profile", {
      full_name: cleanText(profileForm.full_name),
      email: cleanText(profileForm.email).toLowerCase(),
      phone: normalizePhone(profileForm.phone),
      age: cleanText(profileForm.age),
      gender: cleanText(profileForm.gender),
      address: cleanText(profileForm.address)
    });
    profile.value = response.data.profile;
    fillForm(response.data.profile);
    updateUser({ full_name: response.data.profile.full_name });
    showMessage("Profile updated successfully.");
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  } finally {
    loading.value = false;
  }
}

onMounted(loadProfile);
</script>

<template>
  <section class="page-shell">
    <div class="container">
      <div class="hero-panel mb-4">
        <span class="brand-pill mb-3 bg-white text-dark">Profile</span>
        <h1 class="h2 fw-bold mb-2">{{ profile?.full_name || "Patient Profile" }}</h1>
        <p class="mb-0">Your account details are moved here so the main dashboard stays cleaner.</p>
      </div>

      <div class="row justify-content-center">
        <div class="col-xl-8">
          <div class="panel-card p-4 p-lg-5">
            <div class="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-4">
              <h2 class="section-title h4 mb-0">Update Profile</h2>
              <RouterLink to="/patient" class="btn btn-outline-primary btn-sm">
                Back to Dashboard
              </RouterLink>
            </div>

            <AlertBox :message="alertMessage" :type="alertType" />

            <form class="row g-3" @submit.prevent="saveProfile">
              <div class="col-12">
                <label class="form-label">Full Name</label>
                <input
                  v-model="profileForm.full_name"
                  class="form-control"
                  required
                  minlength="3"
                  maxlength="120"
                  pattern="[A-Za-z][A-Za-z\s.'-]*"
                  title="Use letters, spaces, apostrophes, dots, or hyphens only."
                />
              </div>
              <div class="col-md-6">
                <label class="form-label">Email</label>
                <input v-model="profileForm.email" type="email" class="form-control" />
              </div>
              <div class="col-md-6">
                <label class="form-label">Phone</label>
                <input
                  v-model="profileForm.phone"
                  class="form-control"
                  inputmode="numeric"
                  pattern="[0-9\s()+-]{10,20}"
                  title="Enter a valid phone number with 10 to 15 digits."
                />
              </div>
              <div class="col-md-4">
                <label class="form-label">Age</label>
                <input v-model="profileForm.age" type="number" min="0" max="120" class="form-control" />
              </div>
              <div class="col-md-4">
                <label class="form-label">Gender</label>
                <select v-model="profileForm.gender" class="form-select">
                  <option value="">Select</option>
                  <option>Male</option>
                  <option>Female</option>
                  <option>Other</option>
                </select>
              </div>
              <div class="col-12">
                <label class="form-label">Address</label>
                <textarea v-model="profileForm.address" class="form-control" rows="3" maxlength="250"></textarea>
              </div>
              <div class="col-12">
                <button class="btn btn-primary mt-1" type="submit" :disabled="loading">
                  {{ loading ? "Saving..." : "Save Profile" }}
                </button>
              </div>
            </form>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
