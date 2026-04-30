<script setup>
import { computed } from "vue";
import { useRouter } from "vue-router";
import { clearAuth, roleHome } from "../services/auth";

const props = defineProps({
  user: {
    type: Object,
    default: null
  }
});

const router = useRouter();

const homeLink = computed(() => roleHome(props.user?.role));
const profileLink = computed(() => {
  if (props.user?.role === "patient") {
    return "/patient/profile";
  }

  return roleHome(props.user?.role);
});
const userInitials = computed(() => {
  if (!props.user?.full_name) {
    return "U";
  }

  return props.user.full_name
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((item) => item[0].toUpperCase())
    .join("");
});

function logout() {
  clearAuth();
  router.push("/login");
}
</script>

<template>
  <nav class="navbar navbar-expand-lg navbar-hms sticky-top">
    <div class="container">
      <RouterLink class="navbar-brand fw-bold text-primary" :to="homeLink">
        CareFlow HMS
      </RouterLink>

      <button
        class="navbar-toggler"
        type="button"
        data-bs-toggle="collapse"
        data-bs-target="#mainNavbar"
      >
        <span class="navbar-toggler-icon"></span>
      </button>

      <div id="mainNavbar" class="collapse navbar-collapse">
        <ul class="navbar-nav me-auto mb-2 mb-lg-0" v-if="user">
          <li class="nav-item" v-if="user.role === 'patient'">
            <RouterLink class="nav-link" to="/patient">Patient Dashboard</RouterLink>
          </li>
          <li class="nav-item" v-if="user.role === 'patient'">
            <RouterLink class="nav-link" to="/booking">Booking</RouterLink>
          </li>
          <li class="nav-item" v-if="user.role === 'doctor'">
            <RouterLink class="nav-link" to="/doctor">Doctor Dashboard</RouterLink>
          </li>
          <li class="nav-item" v-if="user.role === 'admin'">
            <RouterLink class="nav-link" to="/admin">Admin Dashboard</RouterLink>
          </li>
        </ul>

        <ul class="navbar-nav ms-auto align-items-lg-center gap-lg-2">
          <template v-if="user">
            <li class="nav-item dropdown">
              <button
                class="btn profile-trigger dropdown-toggle"
                type="button"
                data-bs-toggle="dropdown"
                aria-expanded="false"
              >
                <span class="profile-avatar">{{ userInitials }}</span>
              </button>
              <ul class="dropdown-menu dropdown-menu-end shadow-sm border-0 mt-2">
                <li class="px-3 py-2 border-bottom">
                  <div class="fw-semibold">{{ user.full_name }}</div>
                  <div class="small text-muted text-capitalize">{{ user.role }}</div>
                </li>
                <li>
                  <RouterLink class="dropdown-item" :to="profileLink">Profile</RouterLink>
                </li>
                <li>
                  <button class="dropdown-item text-danger" @click="logout">
                    Logout
                  </button>
                </li>
              </ul>
            </li>
          </template>

          <template v-else>
            <li class="nav-item">
              <RouterLink class="nav-link" to="/login">Login</RouterLink>
            </li>
            <li class="nav-item">
              <RouterLink class="btn btn-primary btn-sm" to="/register">Patient Register</RouterLink>
            </li>
          </template>
        </ul>
      </div>
    </div>
  </nav>
</template>
