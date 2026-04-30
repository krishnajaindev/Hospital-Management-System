<script setup>
import { computed, onMounted, onUnmounted, ref } from "vue";
import { useRouter } from "vue-router";
import AlertBox from "../components/AlertBox.vue";
import StatCard from "../components/StatCard.vue";
import api, { getErrorMessage } from "../services/api";

const router = useRouter();
const alertMessage = ref("");
const alertType = ref("success");
const dashboard = ref({
  profile: null,
  departments: [],
  upcoming_appointments: [],
  history: []
});
const exportJobs = ref([]);
let exportPollingTimer = null;

function showMessage(message, type = "success") {
  alertMessage.value = message;
  alertType.value = type;
}

function badgeClass(status) {
  return `status-badge status-${status}`;
}

const activeAppointments = computed(() =>
  dashboard.value.upcoming_appointments.filter((item) => item.status === "booked")
);

async function loadDashboard() {
  try {
    const response = await api.get("/api/patient/dashboard");
    dashboard.value = response.data;
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

async function loadExports() {
  try {
    const response = await api.get("/api/patient/exports");
    exportJobs.value = response.data.jobs;
    setupExportPolling();
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

function setupExportPolling() {
  const hasRunningExport = exportJobs.value.some((job) =>
    ["pending", "processing"].includes(job.status)
  );

  if (hasRunningExport && !exportPollingTimer) {
    exportPollingTimer = window.setInterval(loadExports, 5000);
  }

  if (!hasRunningExport && exportPollingTimer) {
    window.clearInterval(exportPollingTimer);
    exportPollingTimer = null;
  }
}

async function cancelAppointment(id) {
  try {
    await api.post(`/api/patient/appointments/${id}/cancel`);
    showMessage("Appointment cancelled successfully.");
    await loadDashboard();
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

function goToReschedule(appointment) {
  router.push(`/booking?reschedule=${appointment.id}&doctor_id=${appointment.doctor.id}`);
}

async function triggerExport() {
  try {
    await api.post("/api/patient/exports");
    showMessage("Export job started. The list will refresh automatically.");
    await loadExports();
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

async function downloadExport(job) {
  try {
    const response = await api.get(`/api/patient/exports/${job.id}/download`, {
      responseType: "blob"
    });
    const downloadUrl = window.URL.createObjectURL(new Blob([response.data]));
    const link = document.createElement("a");
    link.href = downloadUrl;
    link.setAttribute("download", job.file_name || "patient_history.csv");
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(downloadUrl);
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

onMounted(async () => {
  await Promise.all([loadDashboard(), loadExports()]);
});

onUnmounted(() => {
  if (exportPollingTimer) {
    window.clearInterval(exportPollingTimer);
    exportPollingTimer = null;
  }
});
</script>

<template>
  <section class="page-shell">
    <div class="container">
      <div class="hero-panel mb-4">
        <span class="brand-pill mb-3 bg-white text-dark">Patient Dashboard</span>
        <h1 class="h2 fw-bold mb-2">{{ dashboard.profile?.full_name || "Patient" }}</h1>
        <p class="mb-0">
          View departments, manage appointments, and export treatment history.
        </p>
      </div>

      <AlertBox :message="alertMessage" :type="alertType" />

      <div class="row g-3 mb-4">
        <div class="col-md-3">
          <StatCard label="Upcoming Booked" :value="activeAppointments.length" tone="primary" />
        </div>
        <div class="col-md-3">
          <StatCard label="History Records" :value="dashboard.history.length" tone="success" />
        </div>
        <div class="col-md-3">
          <StatCard label="Departments" :value="dashboard.departments.length" tone="warning" />
        </div>
        <div class="col-md-3">
          <div class="panel-card h-100 p-3 d-flex flex-column justify-content-between">
            <div>
              <div class="mini-label mb-2">Profile</div>
              <div class="fw-semibold">{{ dashboard.profile?.email || dashboard.profile?.phone || "Manage account" }}</div>
            </div>
            <RouterLink to="/patient/profile" class="btn btn-outline-primary btn-sm mt-3">
              Open Profile
            </RouterLink>
          </div>
        </div>
      </div>

      <div class="row g-4">
        <div class="col-12">
          <div class="panel-card p-4">
            <div class="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-3">
              <h2 class="section-title h5 mb-0">Departments</h2>
              <RouterLink to="/booking" class="btn btn-primary btn-sm">Book Appointment</RouterLink>
            </div>
            <div class="row g-3">
              <div v-for="department in dashboard.departments" :key="department.id" class="col-md-6">
                <div class="border rounded-4 p-3 h-100">
                  <div class="fw-semibold">{{ department.name }}</div>
                  <div class="text-muted small">{{ department.description }}</div>
                  <div class="small mt-2">Doctors: {{ department.doctor_count }}</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="row g-4 mt-1">
        <div class="col-xl-7">
          <div class="panel-card p-4">
            <h2 class="section-title h5 mb-3">Booked Appointments</h2>
            <div class="table-responsive">
              <table class="table table-hover align-middle mb-0">
                <thead class="table-light">
                  <tr>
                    <th>Doctor</th>
                    <th>Schedule</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="appointment in activeAppointments" :key="appointment.id">
                    <td>{{ appointment.doctor.full_name }}</td>
                    <td>{{ appointment.appointment_date }} {{ appointment.appointment_time }}</td>
                    <td>
                      <span :class="badgeClass(appointment.status)">{{ appointment.status }}</span>
                    </td>
                    <td class="d-flex gap-2 flex-wrap">
                      <button class="btn btn-sm btn-outline-primary" @click="goToReschedule(appointment)">
                        Reschedule
                      </button>
                      <button class="btn btn-sm btn-outline-danger" @click="cancelAppointment(appointment.id)">
                        Cancel
                      </button>
                    </td>
                  </tr>
                  <tr v-if="!activeAppointments.length">
                    <td colspan="4" class="text-center text-muted py-4">No booked appointments.</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div class="col-xl-5">
          <div class="panel-card p-4">
            <div class="d-flex justify-content-between align-items-center mb-3">
              <h2 class="section-title h5 mb-0">CSV Export</h2>
              <button class="btn btn-primary btn-sm" @click="triggerExport">Export History</button>
            </div>
            <div class="table-responsive">
              <table class="table table-sm align-middle mb-0">
                <thead class="table-light">
                  <tr>
                    <th>Status</th>
                    <th>Created</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="job in exportJobs" :key="job.id">
                    <td>
                      <span :class="badgeClass(job.status === 'processing' ? 'booked' : job.status)">
                        {{ job.status }}
                      </span>
                    </td>
                    <td>{{ job.created_at.slice(0, 10) }}</td>
                    <td>
                      <button
                        class="btn btn-sm btn-outline-primary"
                        :disabled="job.status !== 'completed'"
                        @click="downloadExport(job)"
                      >
                        Download
                      </button>
                    </td>
                  </tr>
                  <tr v-if="!exportJobs.length">
                    <td colspan="3" class="text-center text-muted py-3">No export jobs yet.</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      <div class="row g-4 mt-1">
        <div class="col-12">
          <div class="panel-card p-4">
            <h2 class="section-title h5 mb-3">Treatment History</h2>
            <div class="table-responsive">
              <table class="table table-hover align-middle mb-0">
                <thead class="table-light">
                  <tr>
                    <th>Date</th>
                    <th>Doctor</th>
                    <th>Status</th>
                    <th>Diagnosis</th>
                    <th>Prescription</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="item in dashboard.history" :key="item.id">
                    <td>{{ item.appointment_date }} {{ item.appointment_time }}</td>
                    <td>{{ item.doctor.full_name }}</td>
                    <td>
                      <span :class="badgeClass(item.status)">{{ item.status }}</span>
                    </td>
                    <td>{{ item.diagnosis || "-" }}</td>
                    <td>{{ item.prescription || "-" }}</td>
                  </tr>
                  <tr v-if="!dashboard.history.length">
                    <td colspan="5" class="text-center text-muted py-4">No treatment history available.</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
