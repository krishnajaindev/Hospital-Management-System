<script setup>
import { onMounted, reactive, ref } from "vue";
import AlertBox from "../components/AlertBox.vue";
import StatCard from "../components/StatCard.vue";
import api, { getErrorMessage } from "../services/api";
import { cleanText, findFirstError, validateDateTimePair, validateTextLength } from "../services/validation";

const alertMessage = ref("");
const alertType = ref("success");
const dashboard = ref({
  doctor: null,
  today_appointments: [],
  week_appointments: [],
  patients: [],
  availability: []
});
const historyRecords = ref([]);
const historyPatientName = ref("");

const availabilityForm = reactive({
  available_date: "",
  slot_time: ""
});

const treatmentForm = reactive({
  appointment_id: "",
  diagnosis: "",
  prescription: "",
  notes: ""
});

function showMessage(message, type = "success") {
  alertMessage.value = message;
  alertType.value = type;
}

function badgeClass(status) {
  return `status-badge status-${status}`;
}

function prepareTreatment(appointment) {
  treatmentForm.appointment_id = appointment.id;
  treatmentForm.diagnosis = appointment.diagnosis || "";
  treatmentForm.prescription = appointment.prescription || "";
  treatmentForm.notes = appointment.notes || "";
}

async function loadDashboard() {
  try {
    const response = await api.get("/api/doctor/dashboard");
    dashboard.value = response.data;
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

async function addAvailability() {
  const validationError = validateDateTimePair(
    availabilityForm.available_date,
    availabilityForm.slot_time,
    "Availability date and time"
  );
  if (validationError) {
    showMessage(validationError, "danger");
    return;
  }

  try {
    await api.post("/api/doctor/availability", {
      slots: [
        {
          available_date: cleanText(availabilityForm.available_date),
          slot_time: cleanText(availabilityForm.slot_time)
        }
      ]
    });
    showMessage("Availability added successfully.");
    availabilityForm.available_date = "";
    availabilityForm.slot_time = "";
    await loadDashboard();
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

async function completeAppointment() {
  if (!treatmentForm.appointment_id) {
    showMessage("Choose an appointment first.", "danger");
    return;
  }

  const validationError = findFirstError([
    validateTextLength("Diagnosis", treatmentForm.diagnosis, 500, true),
    validateTextLength("Prescription", treatmentForm.prescription, 500, true),
    validateTextLength("Notes", treatmentForm.notes, 500)
  ]);
  if (validationError) {
    showMessage(validationError, "danger");
    return;
  }

  try {
    await api.post(`/api/doctor/appointments/${treatmentForm.appointment_id}/complete`, {
      diagnosis: cleanText(treatmentForm.diagnosis),
      prescription: cleanText(treatmentForm.prescription),
      notes: cleanText(treatmentForm.notes)
    });
    showMessage("Appointment completed successfully.");
    treatmentForm.appointment_id = "";
    treatmentForm.diagnosis = "";
    treatmentForm.prescription = "";
    treatmentForm.notes = "";
    await loadDashboard();
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

async function cancelAppointment(id) {
  try {
    await api.post(`/api/doctor/appointments/${id}/cancel`);
    showMessage("Appointment cancelled successfully.");
    await loadDashboard();
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

async function viewHistory(patient) {
  try {
    const response = await api.get(`/api/doctor/patients/${patient.id}/history`);
    historyRecords.value = response.data.history;
    historyPatientName.value = patient.full_name;
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

onMounted(loadDashboard);
</script>

<template>
  <section class="page-shell">
    <div class="container">
      <div class="hero-panel mb-4">
        <span class="brand-pill mb-3 bg-white text-dark">Doctor Dashboard</span>
        <h1 class="h2 fw-bold mb-2">{{ dashboard.doctor?.full_name || "Doctor" }}</h1>
        <p class="mb-1">
          Department: {{ dashboard.doctor?.department?.name || "-" }}
        </p>
        <p class="mb-0">Use one area for schedule, one area for treatment, and one area for history.</p>
      </div>

      <AlertBox :message="alertMessage" :type="alertType" />

      <div class="row g-3 mb-4">
        <div class="col-md-4">
          <StatCard label="Today's Appointments" :value="dashboard.today_appointments.length" tone="primary" />
        </div>
        <div class="col-md-4">
          <StatCard label="This Week" :value="dashboard.week_appointments.length" tone="success" />
        </div>
        <div class="col-md-4">
          <StatCard label="Assigned Patients" :value="dashboard.patients.length" tone="warning" />
        </div>
      </div>

      <div class="row g-4">
        <div class="col-xl-4">
          <div class="panel-card p-4">
            <h2 class="section-title h5 mb-3">Add Availability Slot</h2>
            <form @submit.prevent="addAvailability">
              <div class="mb-3">
                <label class="form-label">Date</label>
                <input v-model="availabilityForm.available_date" type="date" class="form-control" required />
              </div>
              <div class="mb-3">
                <label class="form-label">Time</label>
                <input v-model="availabilityForm.slot_time" type="time" class="form-control" required />
              </div>
              <button class="btn btn-primary" type="submit">Save Slot</button>
            </form>

            <hr class="my-4" />

            <h3 class="h6 fw-bold">Next 7 Days Slots</h3>
            <div class="table-responsive">
              <table class="table table-sm align-middle mb-0">
                <thead class="table-light">
                  <tr>
                    <th>Date</th>
                    <th>Time</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="slot in dashboard.availability" :key="slot.id">
                    <td>{{ slot.available_date }}</td>
                    <td>{{ slot.slot_time }}</td>
                  </tr>
                  <tr v-if="!dashboard.availability.length">
                    <td colspan="2" class="text-center text-muted py-3">No slots added yet.</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div class="col-xl-8">
          <div class="panel-card p-4 mb-4">
            <h2 class="section-title h5 mb-3">Appointments</h2>
            <div class="table-responsive">
              <table class="table table-hover align-middle mb-0">
                <thead class="table-light">
                  <tr>
                    <th>ID</th>
                    <th>Patient</th>
                    <th>Schedule</th>
                    <th>Status</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="appointment in dashboard.week_appointments" :key="appointment.id">
                    <td>{{ appointment.id }}</td>
                    <td>{{ appointment.patient.full_name }}</td>
                    <td>{{ appointment.appointment_date }} {{ appointment.appointment_time }}</td>
                    <td>
                      <span :class="badgeClass(appointment.status)">{{ appointment.status }}</span>
                    </td>
                    <td class="d-flex gap-2 flex-wrap">
                      <button
                        class="btn btn-sm btn-outline-primary"
                        @click="prepareTreatment(appointment)"
                        :disabled="appointment.status !== 'booked'"
                      >
                        Fill Treatment
                      </button>
                      <button
                        class="btn btn-sm btn-outline-danger"
                        @click="cancelAppointment(appointment.id)"
                        :disabled="appointment.status !== 'booked'"
                      >
                        Cancel
                      </button>
                    </td>
                  </tr>
                  <tr v-if="!dashboard.week_appointments.length">
                    <td colspan="5" class="text-center text-muted py-4">No appointments found.</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <div class="panel-card p-4">
            <h2 class="section-title h5 mb-3">Complete Appointment</h2>
            <form @submit.prevent="completeAppointment">
              <div class="mb-3">
                <label class="form-label">Appointment ID</label>
                <input v-model="treatmentForm.appointment_id" class="form-control" readonly />
              </div>
              <div class="mb-3">
                <label class="form-label">Diagnosis</label>
                <textarea v-model="treatmentForm.diagnosis" class="form-control" rows="2" required maxlength="500"></textarea>
              </div>
              <div class="mb-3">
                <label class="form-label">Prescription</label>
                <textarea v-model="treatmentForm.prescription" class="form-control" rows="2" required maxlength="500"></textarea>
              </div>
              <div class="mb-3">
                <label class="form-label">Notes</label>
                <textarea v-model="treatmentForm.notes" class="form-control" rows="2" maxlength="500"></textarea>
              </div>
              <button class="btn btn-primary" type="submit">Mark as Completed</button>
            </form>
          </div>
        </div>
      </div>

      <div class="row g-4 mt-1">
        <div class="col-xl-4">
          <div class="panel-card p-4">
            <h2 class="section-title h5 mb-3">Assigned Patients</h2>
            <div class="d-grid gap-2">
              <button
                v-for="patient in dashboard.patients"
                :key="patient.id"
                class="btn btn-outline-primary text-start"
                @click="viewHistory(patient)"
              >
                {{ patient.full_name }}
              </button>
              <div v-if="!dashboard.patients.length" class="text-muted">No patients assigned this week.</div>
            </div>
          </div>
        </div>

        <div class="col-xl-8">
          <div class="panel-card p-4">
            <h2 class="section-title h5 mb-3">
              Patient History
              <span v-if="historyPatientName" class="text-muted">- {{ historyPatientName }}</span>
            </h2>
            <div class="table-responsive">
              <table class="table table-hover align-middle mb-0">
                <thead class="table-light">
                  <tr>
                    <th>Date</th>
                    <th>Status</th>
                    <th>Diagnosis</th>
                    <th>Prescription</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="item in historyRecords" :key="item.id">
                    <td>{{ item.appointment_date }} {{ item.appointment_time }}</td>
                    <td>
                      <span :class="badgeClass(item.status)">{{ item.status }}</span>
                    </td>
                    <td>{{ item.diagnosis || "-" }}</td>
                    <td>{{ item.prescription || "-" }}</td>
                  </tr>
                  <tr v-if="!historyRecords.length">
                    <td colspan="4" class="text-center text-muted py-4">Select a patient to see history.</td>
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
