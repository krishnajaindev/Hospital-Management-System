import { createRouter, createWebHistory } from "vue-router";
import AdminDashboard from "../pages/AdminDashboard.vue";
import AppointmentBooking from "../pages/AppointmentBooking.vue";
import DoctorDashboard from "../pages/DoctorDashboard.vue";
import HomePage from "../pages/HomePage.vue";
import LoginPage from "../pages/LoginPage.vue";
import NotFoundPage from "../pages/NotFoundPage.vue";
import PatientDashboard from "../pages/PatientDashboard.vue";
import PatientProfilePage from "../pages/PatientProfilePage.vue";
import RegisterPage from "../pages/RegisterPage.vue";
import { getAuthState, roleHome } from "../services/auth";

const routes = [
  { path: "/", component: HomePage, meta: { guestOnly: true } },
  { path: "/login", component: LoginPage, meta: { guestOnly: true } },
  { path: "/register", component: RegisterPage, meta: { guestOnly: true } },
  { path: "/admin", component: AdminDashboard, meta: { requiresAuth: true, role: "admin" } },
  { path: "/doctor", component: DoctorDashboard, meta: { requiresAuth: true, role: "doctor" } },
  { path: "/patient", component: PatientDashboard, meta: { requiresAuth: true, role: "patient" } },
  { path: "/patient/profile", component: PatientProfilePage, meta: { requiresAuth: true, role: "patient" } },
  { path: "/booking", component: AppointmentBooking, meta: { requiresAuth: true, role: "patient" } },
  { path: "/:pathMatch(.*)*", component: NotFoundPage }
];

const router = createRouter({
  history: createWebHistory(),
  routes
});

router.beforeEach((to) => {
  const auth = getAuthState();
  const isLoggedIn = Boolean(auth.token);
  const currentRole = auth.user?.role;

  if (to.meta.requiresAuth && !isLoggedIn) {
    return "/login";
  }

  if (to.meta.guestOnly && isLoggedIn) {
    return roleHome(currentRole);
  }

  if (to.meta.role && to.meta.role !== currentRole) {
    return roleHome(currentRole);
  }

  return true;
});

export default router;
