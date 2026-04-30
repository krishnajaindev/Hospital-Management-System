<script setup>
import { computed, onMounted, reactive, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import AlertBox from "../components/AlertBox.vue";
import api, { getErrorMessage } from "../services/api";
import { cleanText, validateTextLength } from "../services/validation";

const route = useRoute();
const router = useRouter();
const alertMessage = ref("");
const alertType = ref("success");
const departments = ref([]);
const doctors = ref([]);
const slots = ref([]);
const selectedDoctor = ref(null);
const selectedSlot = ref(null);

const filters = reactive({
  search: "",
  department_id: ""
});

const bookingForm = reactive({
  reason: ""
});

const isRescheduleMode = computed(() => Boolean(route.query.reschedule));
const selectedAppointmentId = computed(() => route.query.reschedule);

function showMessage(message, type = "success") {
  alertMessage.value = message;
  alertType.value = type;
}

async function loadDepartments() {
  const response = await api.get("/api/patient/departments");
  departments.value = response.data.departments;
}

async function searchDoctors() {
  try {
    const response = await api.get("/api/patient/doctors", {
      params: {
        search: filters.search || undefined,
        department_id: filters.department_id || undefined
      }
    });
    doctors.value = response.data.doctors;
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

async function loadSlots(doctor) {
  selectedDoctor.value = doctor;
  selectedSlot.value = null;

  try {
    const response = await api.get(`/api/patient/doctor-slots/${doctor.id}`);
    slots.value = response.data.slots;
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

async function submitAppointment() {
  if (!selectedDoctor.value || !selectedSlot.value) {
    showMessage("Select a doctor and a slot first.", "danger");
    return;
  }

  const reasonError = validateTextLength("Reason", bookingForm.reason, 250);
  if (reasonError) {
    showMessage(reasonError, "danger");
    return;
  }

  try {
    if (isRescheduleMode.value) {
      await api.put(`/api/patient/appointments/${selectedAppointmentId.value}/reschedule`, {
        appointment_date: selectedSlot.value.available_date,
        appointment_time: selectedSlot.value.slot_time
      });
      showMessage("Appointment rescheduled successfully.");
    } else {
      await api.post("/api/patient/appointments", {
        doctor_id: selectedDoctor.value.id,
        appointment_date: selectedSlot.value.available_date,
        appointment_time: selectedSlot.value.slot_time,
        reason: cleanText(bookingForm.reason)
      });
      showMessage("Appointment booked successfully.");
    }

    setTimeout(() => router.push("/patient"), 700);
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

async function initializeFromQuery() {
  await Promise.all([loadDepartments(), searchDoctors()]);

  const doctorId = Number(route.query.doctor_id || 0);
  if (doctorId) {
    const doctor = doctors.value.find((item) => item.id === doctorId);
    if (doctor) {
      await loadSlots(doctor);
    }
  }
}

watch(
  () => route.fullPath,
  () => {
    initializeFromQuery();
  }
);

onMounted(initializeFromQuery);
</script>

<template>
  <section class="page-shell">
    <div class="container">
      <div class="hero-panel mb-4">
        <span class="brand-pill mb-3 bg-white text-dark">Appointment Booking</span>
        <h1 class="h2 fw-bold mb-2">
          {{ isRescheduleMode ? "Reschedule your appointment" : "Book a new appointment" }}
        </h1>
        <p class="mb-0">Search a department, choose a doctor, then pick one available slot.</p>
      </div>

      <AlertBox :message="alertMessage" :type="alertType" />

      <div class="row g-4">
        <div class="col-xl-4">
          <div class="panel-card p-4">
            <h2 class="section-title h5 mb-3">Search Doctors</h2>
            <div class="mb-3">
              <label class="form-label">Search</label>
              <input v-model="filters.search" class="form-control" placeholder="Doctor or department" />
            </div>
            <div class="mb-3">
              <label class="form-label">Department</label>
              <select v-model="filters.department_id" class="form-select">
                <option value="">All departments</option>
                <option v-for="department in departments" :key="department.id" :value="department.id">
                  {{ department.name }}
                </option>
              </select>
            </div>
            <button class="btn btn-primary w-100" @click="searchDoctors">Search Doctors</button>
          </div>
        </div>

        <div class="col-xl-8">
          <div class="panel-card p-4">
            <h2 class="section-title h5 mb-3">Doctors</h2>
            <div class="table-responsive">
              <table class="table table-hover align-middle mb-0">
                <thead class="table-light">
                  <tr>
                    <th>Name</th>
                    <th>Department</th>
                    <th>Qualification</th>
                    <th>Action</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="doctor in doctors" :key="doctor.id">
                    <td>{{ doctor.full_name }}</td>
                    <td>{{ doctor.department.name }}</td>
                    <td>{{ doctor.qualification || "-" }}</td>
                    <td>
                      <button class="btn btn-sm btn-outline-primary" @click="loadSlots(doctor)">View Slots</button>
                    </td>
                  </tr>
                  <tr v-if="!doctors.length">
                    <td colspan="4" class="text-center text-muted py-4">No doctors found.</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </div>

      <div class="row g-4 mt-1">
        <div class="col-xl-7">
          <div class="panel-card p-4">
            <h2 class="section-title h5 mb-3">
              Available Slots
              <span v-if="selectedDoctor" class="text-muted">- {{ selectedDoctor.full_name }}</span>
            </h2>
            <div class="table-responsive">
              <table class="table table-hover align-middle mb-0">
                <thead class="table-light">
                  <tr>
                    <th>Date</th>
                    <th>Time</th>
                    <th>Choose</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="slot in slots" :key="slot.id">
                    <td>{{ slot.available_date }}</td>
                    <td>{{ slot.slot_time }}</td>
                    <td>
                      <button
                        class="btn btn-sm"
                        :class="selectedSlot?.id === slot.id ? 'btn-primary' : 'btn-outline-primary'"
                        @click="selectedSlot = slot"
                      >
                        {{ selectedSlot?.id === slot.id ? "Selected" : "Select" }}
                      </button>
                    </td>
                  </tr>
                  <tr v-if="!slots.length">
                    <td colspan="3" class="text-center text-muted py-4">Choose a doctor to see slots.</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>

        <div class="col-xl-5">
          <div class="panel-card p-4">
            <h2 class="section-title h5 mb-3">Confirm Appointment</h2>
            <form @submit.prevent="submitAppointment">
              <div class="mb-3">
                <div class="mini-label">Doctor</div>
                <div class="fw-semibold">{{ selectedDoctor?.full_name || "Not selected" }}</div>
              </div>
              <div class="mb-3">
                <div class="mini-label">Slot</div>
                <div class="fw-semibold">
                  {{ selectedSlot ? `${selectedSlot.available_date} ${selectedSlot.slot_time}` : "Not selected" }}
                </div>
              </div>
              <div class="mb-3" v-if="!isRescheduleMode">
                <label class="form-label">Reason</label>
                <textarea v-model="bookingForm.reason" class="form-control" rows="3" maxlength="250"></textarea>
              </div>
              <button class="btn btn-primary w-100" type="submit">
                {{ isRescheduleMode ? "Reschedule Appointment" : "Book Appointment" }}
              </button>
            </form>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
