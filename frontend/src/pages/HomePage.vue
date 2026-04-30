<template>
  <section class="landing-shell">
    <div class="container">
      <div class="landing-hero overflow-hidden">
        <div class="row align-items-center g-4">
          <div class="col-lg-6">
            <span class="brand-pill bg-white text-dark mb-3">Hospital Management System</span>
            <h1 class="landing-title mb-3">
              One clean system for hospital staff, doctors, and patients
            </h1>
            <p class="landing-text mb-4">
              Manage appointments, treatment history, doctor availability, and patient records
              from one simple web application that is easy to present and easy to use.
            </p>

            <div class="d-flex flex-wrap gap-3">
              <RouterLink to="/login" class="btn btn-light btn-lg px-4">
                Login
              </RouterLink>
              <RouterLink to="/register" class="btn btn-outline-light btn-lg px-4">
                Patient Register
              </RouterLink>
            </div>

            <div class="row g-3 mt-4">
              <div class="col-sm-4">
                <div class="landing-stat">
                  <div class="landing-stat-value">3</div>
                  <div class="landing-stat-label">User Roles</div>
                </div>
              </div>
              <div class="col-sm-4">
                <div class="landing-stat">
                  <div class="landing-stat-value">7 Days</div>
                  <div class="landing-stat-label">Doctor Slots</div>
                </div>
              </div>
              <div class="col-sm-4">
                <div class="landing-stat">
                  <div class="landing-stat-value">JWT</div>
                  <div class="landing-stat-label">Secure Login</div>
                </div>
              </div>
            </div>
          </div>

          <div class="col-lg-6">
            <div class="landing-visual">
              <div class="landing-visual-card card-a">
                <div class="mini-label text-white-50 mb-2">Admin</div>
                <h3 class="h5 mb-2">Control the hospital system</h3>
                <p class="mb-0">Manage doctors, users, appointments, and dashboard counts.</p>
              </div>

              <div class="landing-visual-card card-b">
                <div class="mini-label text-white-50 mb-2">Doctor</div>
                <h3 class="h5 mb-2">Handle visits with clarity</h3>
                <p class="mb-0">Set availability, complete appointments, and maintain treatment history.</p>
              </div>

              <div class="landing-visual-card card-c">
                <div class="mini-label text-white-50 mb-2">Patient</div>
                <h3 class="h5 mb-2">Book and track appointments</h3>
                <p class="mb-0">Search departments, choose doctors, and download treatment history.</p>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div class="row g-4 mt-1">
        <div class="col-lg-4">
          <div class="panel-card landing-info-card h-100 p-4">
            <div class="landing-icon">A</div>
            <h2 class="section-title h5 mt-3">Admin Workflow</h2>
            <p class="text-muted mb-0">
              View hospital statistics, manage doctors, search users, and blacklist accounts when needed.
            </p>
          </div>
        </div>

        <div class="col-lg-4">
          <div class="panel-card landing-info-card h-100 p-4">
            <div class="landing-icon">D</div>
            <h2 class="section-title h5 mt-3">Doctor Workflow</h2>
            <p class="text-muted mb-0">
              Check weekly appointments, provide diagnosis and prescription, and review patient history.
            </p>
          </div>
        </div>

        <div class="col-lg-4">
          <div class="panel-card landing-info-card h-100 p-4">
            <div class="landing-icon">P</div>
            <h2 class="section-title h5 mt-3">Patient Workflow</h2>
            <p class="text-muted mb-0">
              Browse departments, search doctors, book or reschedule appointments, and export records.
            </p>
          </div>
        </div>
      </div>

      <div class="row g-4 mt-1">
        <div class="col-lg-7">
          <div class="panel-card p-4 p-lg-5 h-100">
            <span class="brand-pill mb-3">Why This Design Works</span>
            <h2 class="section-title h3 mb-3">Designed for clarity and daily hospital use</h2>
            <div class="row g-3">
              <div class="col-md-6">
                <div class="landing-check-card">
                  <div class="fw-semibold mb-1">Clear role separation</div>
                  <div class="text-muted small">Each user gets a focused workspace based on responsibilities.</div>
                </div>
              </div>
              <div class="col-md-6">
                <div class="landing-check-card">
                  <div class="fw-semibold mb-1">Minimal UI clutter</div>
                  <div class="text-muted small">Important actions stay visible without overwhelming the interface.</div>
                </div>
              </div>
              <div class="col-md-6">
                <div class="landing-check-card">
                  <div class="fw-semibold mb-1">Simple backend flow</div>
                  <div class="text-muted small">Flask APIs, SQLite, Redis, and Celery support a clean and reliable workflow.</div>
                </div>
              </div>
              <div class="col-md-6">
                <div class="landing-check-card">
                  <div class="fw-semibold mb-1">Practical deployment</div>
                  <div class="text-muted small">The system is lightweight, local-friendly, and easy to maintain.</div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div class="col-lg-5">
          <div class="landing-side-panel h-100">
            <span class="brand-pill bg-white text-dark mb-3">Quick Access</span>
            <h2 class="h3 fw-bold mb-3">Start using the system in one click</h2>
            <p class="mb-4">
              Login if you already have an account, or create a patient account to start booking appointments.
            </p>
            <div class="d-grid gap-3">
              <RouterLink to="/login" class="btn btn-dark btn-lg">Go to Login</RouterLink>
              <RouterLink to="/register" class="btn btn-outline-dark btn-lg">Create Patient Account</RouterLink>
            </div>
          </div>
        </div>
      </div>
    </div>
  </section>
</template>
