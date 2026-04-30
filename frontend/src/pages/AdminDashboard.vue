<script setup>
import { onMounted, reactive, ref } from "vue";
import AlertBox from "../components/AlertBox.vue";
import StatCard from "../components/StatCard.vue";
import api, { getErrorMessage } from "../services/api";
import {
  cleanText,
  findFirstError,
  normalizePhone,
  validateDepartment,
  validateEmail,
  validateExperienceYears,
  validateFullName,
  validatePassword,
  validatePhone,
  validateTextLength,
  validateUsername
} from "../services/validation";

const loading = ref(false);
const alertMessage = ref("");
const alertType = ref("success");

const stats = ref({
  doctor_count: 0,
  patient_count: 0,
  appointment_count: 0,
  booked_count: 0,
  completed_count: 0,
  cancelled_count: 0
});
const departments = ref([]);
const doctors = ref([]);
const patients = ref([]);
const appointments = ref([]);
const doctorSearch = ref("");
const patientSearch = ref("");

const doctorForm = reactive({
  id: null,
  full_name: "",
  username: "",
  password: "",
  email: "",
  phone: "",
  department_id: "",
  qualification: "",
  room_number: "",
  experience_years: "",
  bio: "",
  is_active: true
});

function showMessage(message, type = "success") {
  alertMessage.value = message;
  alertType.value = type;
}

function resetDoctorForm() {
  Object.assign(doctorForm, {
    id: null,
    full_name: "",
    username: "",
    password: "",
    email: "",
    phone: "",
    department_id: "",
    qualification: "",
    room_number: "",
    experience_years: "",
    bio: "",
    is_active: true
  });
}

function editDoctor(doctor) {
  doctorForm.id = doctor.id;
  doctorForm.full_name = doctor.full_name;
  doctorForm.username = doctor.username;
  doctorForm.password = "";
  doctorForm.email = doctor.email || "";
  doctorForm.phone = doctor.phone || "";
  doctorForm.department_id = doctor.department.id;
  doctorForm.qualification = doctor.qualification || "";
  doctorForm.room_number = doctor.room_number || "";
  doctorForm.experience_years = doctor.experience_years ?? "";
  doctorForm.bio = doctor.bio || "";
  doctorForm.is_active = doctor.is_active;
}

function badgeClass(status) {
  return `status-badge status-${status}`;
}

async function loadStats() {
  const response = await api.get("/api/admin/dashboard");
  stats.value = response.data.stats;
}

async function loadDepartments() {
  const response = await api.get("/api/admin/departments");
  departments.value = response.data.departments;
}

async function loadDoctors() {
  const response = await api.get("/api/admin/doctors", {
    params: {
      search: doctorSearch.value || undefined
    }
  });
  doctors.value = response.data.doctors;
}

async function loadPatients() {
  const response = await api.get("/api/admin/patients", {
    params: {
      search: patientSearch.value || undefined
    }
  });
  patients.value = response.data.patients;
}

async function loadAppointments() {
  const response = await api.get("/api/admin/appointments");
  appointments.value = response.data.appointments;
}

async function loadAll() {
  loading.value = true;
  try {
    await Promise.all([
      loadStats(),
      loadDepartments(),
      loadDoctors(),
      loadPatients(),
      loadAppointments()
    ]);
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  } finally {
    loading.value = false;
  }
}

async function saveDoctor() {
  const validationError = findFirstError([
    validateFullName(doctorForm.full_name),
    doctorForm.id ? "" : validateUsername(doctorForm.username),
    validatePassword(doctorForm.password, !doctorForm.id),
    validateEmail(doctorForm.email),
    validatePhone(doctorForm.phone),
    validateDepartment(doctorForm.department_id),
    validateExperienceYears(doctorForm.experience_years),
    validateTextLength("Qualification", doctorForm.qualification, 120),
    validateTextLength("Room number", doctorForm.room_number, 20),
    validateTextLength("Bio", doctorForm.bio, 500)
  ]);

  if (validationError) {
    showMessage(validationError, "danger");
    return;
  }

  try {
    const payload = {
      full_name: cleanText(doctorForm.full_name),
      email: cleanText(doctorForm.email).toLowerCase(),
      phone: normalizePhone(doctorForm.phone),
      department_id: doctorForm.department_id,
      qualification: cleanText(doctorForm.qualification),
      room_number: cleanText(doctorForm.room_number),
      experience_years: cleanText(doctorForm.experience_years),
      bio: cleanText(doctorForm.bio),
      is_active: doctorForm.is_active
    };

    if (doctorForm.id) {
      await api.put(`/api/admin/doctors/${doctorForm.id}`, payload);
      showMessage("Doctor updated successfully.");
    } else {
      await api.post("/api/admin/doctors", {
        ...payload,
        username: cleanText(doctorForm.username).toLowerCase(),
        password: cleanText(doctorForm.password)
      });
      showMessage("Doctor created successfully.");
    }

    resetDoctorForm();
    await loadAll();
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

async function removeDoctor(id) {
  try {
    const response = await api.delete(`/api/admin/doctors/${id}`);
    showMessage(response.data.message || "Doctor removed successfully.");
    await loadAll();
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

async function toggleBlacklist(userId, isBlacklisted) {
  try {
    const action = isBlacklisted ? "unblacklist" : "blacklist";
    await api.post(`/api/admin/${action}/${userId}`);
    showMessage(isBlacklisted ? "User removed from blacklist." : "User blacklisted successfully.");
    await loadAll();
  } catch (error) {
    showMessage(getErrorMessage(error), "danger");
  }
}

onMounted(loadAll);
</script>

<template>
  <section class="page-shell">
    <div class="container">
      <div class="hero-panel mb-4">
        <span class="brand-pill mb-3 bg-white text-dark">Admin Dashboard</span>
        <h1 class="h2 fw-bold mb-2">Manage hospital users, doctors, and appointments</h1>
        <p class="mb-0">Each admin action is mapped to one simple Flask API so the flow is easy to explain.</p>
      </div>

      <AlertBox :message="alertMessage" :type="alertType" />

      <div class="row g-3 mb-4">
        <div class="col-md-4 col-lg-2">
          <StatCard label="Doctors" :value="stats.doctor_count" tone="primary" />
        </div>
        <div class="col-md-4 col-lg-2">
          <StatCard label="Patients" :value="stats.patient_count" tone="success" />
        </div>
        <div class="col-md-4 col-lg-2">
          <StatCard label="Appointments" :value="stats.appointment_count" tone="warning" />
        </div>
        <div class="col-md-4 col-lg-2">
          <StatCard label="Booked" :value="stats.booked_count" tone="info" />
        </div>
        <div class="col-md-4 col-lg-2">
          <StatCard label="Completed" :value="stats.completed_count" tone="success" />
        </div>
        <div class="col-md-4 col-lg-2">
          <StatCard label="Cancelled" :value="stats.cancelled_count" tone="danger" />
        </div>
      </div>

      <div class="row g-4">
        <div class="col-xl-5">
          <div class="panel-card p-4">
            <div class="d-flex justify-content-between align-items-center mb-3">
              <h2 class="section-title h5 mb-0">
                {{ doctorForm.id ? "Update Doctor" : "Add Doctor" }}
              </h2>
              <button class="btn btn-outline-secondary btn-sm" @click="resetDoctorForm">Reset</button>
            </div>

            <form @submit.prevent="saveDoctor">
              <div class="row g-3">
                <div class="col-12">
                  <label class="form-label">Full Name</label>
                  <input
                    v-model="doctorForm.full_name"
                    class="form-control"
                    required
                    minlength="3"
                    maxlength="120"
                    pattern="[A-Za-z][A-Za-z\s.'-]*"
                    title="Use letters, spaces, apostrophes, dots, or hyphens only."
                  />
                </div>
                <div class="col-md-6">
                  <label class="form-label">Username</label>
                  <input
                    v-model="doctorForm.username"
                    class="form-control"
                    :disabled="Boolean(doctorForm.id)"
                    :required="!doctorForm.id"
                    minlength="4"
                    maxlength="30"
                    pattern="[A-Za-z][A-Za-z0-9_.]*"
                    title="Start with a letter and use only letters, numbers, dots, or underscores."
                  />
                </div>
                <div class="col-md-6">
                  <label class="form-label">Password</label>
                  <input
                    v-model="doctorForm.password"
                    type="password"
                    class="form-control"
                    :required="!doctorForm.id"
                    minlength="6"
                    title="Use at least 6 characters with one letter and one number."
                  />
                </div>
                <div class="col-md-6">
                  <label class="form-label">Email</label>
                  <input v-model="doctorForm.email" type="email" class="form-control" />
                </div>
                <div class="col-md-6">
                  <label class="form-label">Phone</label>
                  <input
                    v-model="doctorForm.phone"
                    class="form-control"
                    inputmode="numeric"
                    pattern="[0-9\s()+-]{10,20}"
                    title="Enter a valid phone number with 10 to 15 digits."
                  />
                </div>
                <div class="col-md-6">
                  <label class="form-label">Department</label>
                  <select v-model="doctorForm.department_id" class="form-select" required>
                    <option value="">Select department</option>
                    <option v-for="department in departments" :key="department.id" :value="department.id">
                      {{ department.name }}
                    </option>
                  </select>
                </div>
                <div class="col-md-6">
                  <label class="form-label">Qualification</label>
                  <input v-model="doctorForm.qualification" class="form-control" maxlength="120" />
                </div>
                <div class="col-md-6">
                  <label class="form-label">Room Number</label>
                  <input v-model="doctorForm.room_number" class="form-control" maxlength="20" />
                </div>
                <div class="col-md-6">
                  <label class="form-label">Experience Years</label>
                  <input v-model="doctorForm.experience_years" type="number" min="0" max="60" class="form-control" />
                </div>
                <div class="col-12">
                  <label class="form-label">Bio</label>
                  <textarea v-model="doctorForm.bio" class="form-control" rows="3" maxlength="500"></textarea>
                </div>
                <div class="col-12 form-check ms-2">
                  <input id="doctorActive" v-model="doctorForm.is_active" class="form-check-input" type="checkbox" />
                  <label class="form-check-label" for="doctorActive">Doctor is active</label>
                </div>
              </div>

              <button class="btn btn-primary mt-4" type="submit">
                {{ doctorForm.id ? "Update Doctor" : "Create Doctor" }}
              </button>
            </form>
          </div>
        </div>

        <div class="col-xl-7">
          <div class="panel-card p-4 mb-4">
            <div class="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-3">
              <h2 class="section-title h5 mb-0">Doctors</h2>
              <div class="d-flex gap-2">
                <input v-model="doctorSearch" class="form-control" placeholder="Search doctor or department" />
                <button class="btn btn-outline-primary" @click="loadDoctors">Search</button>
              </div>
            </div>

            <div class="table-responsive">
              <table class="table table-hover align-middle mb-0">
                <thead class="table-light">
                  <tr>
                    <th>Name</th>
                    <th>Department</th>
                    <th>Room</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="doctor in doctors" :key="doctor.id">
                    <td>
                      <div class="fw-semibold d-flex align-items-center gap-2 flex-wrap">
                        <span>{{ doctor.full_name }}</span>
                        <span v-if="doctor.is_blacklisted" class="badge text-bg-dark">Blacklisted</span>
                        <span v-else-if="!doctor.is_active" class="badge text-bg-secondary">Inactive</span>
                      </div>
                      <small class="text-muted">{{ doctor.username }}</small>
                    </td>
                    <td>{{ doctor.department.name }}</td>
                    <td>{{ doctor.room_number || "-" }}</td>
                    <td class="d-flex gap-2 flex-wrap">
                      <button class="btn btn-sm btn-outline-primary" @click="editDoctor(doctor)">Edit</button>
                      <button class="btn btn-sm btn-outline-danger" @click="removeDoctor(doctor.id)">Delete</button>
                      <button
                        class="btn btn-sm"
                        :class="doctor.is_blacklisted ? 'btn-success' : 'btn-warning'"
                        @click="toggleBlacklist(doctor.user_id, doctor.is_blacklisted)"
                      >
                        {{ doctor.is_blacklisted ? "Unblacklist" : "Blacklist" }}
                      </button>
                    </td>
                  </tr>
                  <tr v-if="!doctors.length">
                    <td colspan="4" class="text-center text-muted py-4">No doctors found.</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <div class="panel-card p-4">
            <div class="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-3">
              <h2 class="section-title h5 mb-0">Patients</h2>
              <div class="d-flex gap-2">
                <input v-model="patientSearch" class="form-control" placeholder="Search patient by name, id, or contact" />
                <button class="btn btn-outline-primary" @click="loadPatients">Search</button>
              </div>
            </div>

            <div class="table-responsive">
              <table class="table table-hover align-middle mb-0">
                <thead class="table-light">
                  <tr>
                    <th>Name</th>
                    <th>Contact</th>
                    <th>Actions</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="patient in patients" :key="patient.id">
                    <td>
                      <div class="fw-semibold">{{ patient.full_name }}</div>
                      <small class="text-muted">ID: {{ patient.user_id }}</small>
                    </td>
                    <td>
                      <div>{{ patient.phone || "-" }}</div>
                      <small class="text-muted">{{ patient.email || "-" }}</small>
                    </td>
                    <td>
                      <button
                        class="btn btn-sm"
                        :class="patient.is_blacklisted ? 'btn-success' : 'btn-warning'"
                        @click="toggleBlacklist(patient.user_id, patient.is_blacklisted)"
                      >
                        {{ patient.is_blacklisted ? "Unblacklist" : "Blacklist" }}
                      </button>
                    </td>
                  </tr>
                  <tr v-if="!patients.length">
                    <td colspan="3" class="text-center text-muted py-4">No patients found.</td>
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
            <div class="d-flex justify-content-between align-items-center mb-3">
              <h2 class="section-title h5 mb-0">Appointments</h2>
              <button class="btn btn-outline-primary btn-sm" @click="loadAll" :disabled="loading">Refresh</button>
            </div>

            <div class="table-responsive">
              <table class="table table-hover align-middle mb-0">
                <thead class="table-light">
                  <tr>
                    <th>ID</th>
                    <th>Doctor</th>
                    <th>Patient</th>
                    <th>Schedule</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="appointment in appointments" :key="appointment.id">
                    <td>{{ appointment.id }}</td>
                    <td>{{ appointment.doctor.full_name }}</td>
                    <td>{{ appointment.patient.full_name }}</td>
                    <td>{{ appointment.appointment_date }} {{ appointment.appointment_time }}</td>
                    <td>
                      <span :class="badgeClass(appointment.status)">{{ appointment.status }}</span>
                    </td>
                  </tr>
                  <tr v-if="!appointments.length">
                    <td colspan="5" class="text-center text-muted py-4">No appointments found.</td>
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
