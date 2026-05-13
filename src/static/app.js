document.addEventListener("DOMContentLoaded", () => {
  const activitiesList = document.getElementById("activities-list");
  const messageDiv = document.getElementById("message");
  const authStatus = document.getElementById("auth-status");
  const activeUser = document.getElementById("active-user");
  const loginForm = document.getElementById("login-form");
  const sessionActions = document.getElementById("session-actions");
  const logoutBtn = document.getElementById("logout-btn");
  const dashboardContainer = document.getElementById("dashboard-container");
  const dashboardContent = document.getElementById("dashboard-content");

  let authToken = localStorage.getItem("authToken") || "";
  let currentUser = null;

  function authHeaders() {
    if (!authToken) {
      return {};
    }
    return { Authorization: `Bearer ${authToken}` };
  }

  function showMessage(text, kind = "info") {
    messageDiv.textContent = text;
    messageDiv.className = kind;
    messageDiv.classList.remove("hidden");
    setTimeout(() => {
      messageDiv.classList.add("hidden");
    }, 5000);
  }

  function updateAuthUi() {
    if (!currentUser) {
      authStatus.textContent = "Not signed in";
      activeUser.textContent = "";
      sessionActions.classList.add("hidden");
      dashboardContainer.classList.add("hidden");
      return;
    }

    authStatus.textContent = `Signed in as ${currentUser.role}`;
    activeUser.textContent = `${currentUser.username} (${currentUser.email})`;
    sessionActions.classList.remove("hidden");
    dashboardContainer.classList.remove("hidden");
  }

  function renderDashboard(data) {
    if (!currentUser) {
      dashboardContent.innerHTML = "";
      return;
    }

    if (currentUser.role === "student") {
      const enrolled = data.enrolled_activities || [];
      dashboardContent.innerHTML = `
        <p><strong>Student:</strong> ${data.student.username}</p>
        <p><strong>Current Enrollments:</strong></p>
        <ul>
          ${
            enrolled.length > 0
              ? enrolled.map((item) => `<li>${item}</li>`).join("")
              : "<li>No current enrollments</li>"
          }
        </ul>
      `;
      return;
    }

    if (currentUser.role === "advisor") {
      const assigned = data.assigned_activities || {};
      const names = Object.keys(assigned);
      dashboardContent.innerHTML = `
        <p><strong>Advisor:</strong> ${data.advisor.username}</p>
        <p><strong>Assigned Activities:</strong> ${names.length}</p>
      `;
      return;
    }

    dashboardContent.innerHTML = `
      <p><strong>Admin:</strong> ${data.admin.username}</p>
      <p><strong>Total Activities:</strong> ${data.activity_count}</p>
      <p><strong>Total Students:</strong> ${data.student_count}</p>
    `;
  }

  async function fetchDashboard() {
    if (!currentUser) {
      return;
    }

    const endpoint = `/dashboard/${currentUser.role}`;
    const response = await fetch(endpoint, { headers: authHeaders() });
    if (!response.ok) {
      if (response.status === 401 || response.status === 403) {
        showMessage("Your session is no longer authorized.", "error");
      }
      return;
    }
    renderDashboard(await response.json());
  }

  async function fetchCurrentUser() {
    if (!authToken) {
      currentUser = null;
      updateAuthUi();
      return;
    }

    const response = await fetch("/auth/me", { headers: authHeaders() });
    if (!response.ok) {
      authToken = "";
      currentUser = null;
      localStorage.removeItem("authToken");
      updateAuthUi();
      return;
    }

    currentUser = await response.json();
    updateAuthUi();
  }

  async function signup(activityName) {
    const response = await fetch(`/activities/${encodeURIComponent(activityName)}/signup`, {
      method: "POST",
      headers: authHeaders(),
    });
    const result = await response.json();

    if (!response.ok) {
      showMessage(result.detail || "Unable to sign up", "error");
      return;
    }

    showMessage(result.message, "success");
    await fetchActivities();
    await fetchDashboard();
  }

  async function unregister(activityName, email) {
    const response = await fetch(
      `/activities/${encodeURIComponent(activityName)}/unregister?email=${encodeURIComponent(email)}`,
      {
        method: "DELETE",
        headers: authHeaders(),
      }
    );
    const result = await response.json();

    if (!response.ok) {
      showMessage(result.detail || "Unable to unregister", "error");
      return;
    }

    showMessage(result.message, "success");
    await fetchActivities();
    await fetchDashboard();
  }

  async function fetchActivities() {
    try {
      const response = await fetch("/activities");
      const activities = await response.json();
      activitiesList.innerHTML = "";

      Object.entries(activities).forEach(([name, details]) => {
        const activityCard = document.createElement("div");
        activityCard.className = "activity-card";

        const spotsLeft = details.max_participants - details.participants.length;
        const canRegister = currentUser && currentUser.role === "student";
        const canManage = currentUser && ["advisor", "admin"].includes(currentUser.role);

        const participantsHtml = details.participants.length
          ? `<ul class="participants-list">${details.participants
              .map((email) => {
                const removeButton = canManage
                  ? `<button class="delete-btn" data-activity="${name}" data-email="${email}" type="button">Remove</button>`
                  : "";
                return `<li><span class="participant-email">${email}</span>${removeButton}</li>`;
              })
              .join("")}</ul>`
          : "<p><em>No participants yet</em></p>";

        const studentAction = canRegister
          ? `<button class="action-btn" data-signup="${name}" type="button">Register Me</button>`
          : "";

        activityCard.innerHTML = `
          <h4>${name}</h4>
          <p>${details.description}</p>
          <p><strong>Schedule:</strong> ${details.schedule}</p>
          <p><strong>Availability:</strong> ${spotsLeft} spots left</p>
          ${studentAction}
          <div class="participants-container">
            <h5>Participants</h5>
            ${participantsHtml}
          </div>
        `;

        activitiesList.appendChild(activityCard);
      });

      document.querySelectorAll("[data-signup]").forEach((button) => {
        button.addEventListener("click", () => signup(button.getAttribute("data-signup")));
      });

      document.querySelectorAll(".delete-btn").forEach((button) => {
        button.addEventListener("click", () => {
          unregister(button.getAttribute("data-activity"), button.getAttribute("data-email"));
        });
      });
    } catch (error) {
      activitiesList.innerHTML = "<p>Failed to load activities. Please try again later.</p>";
      console.error("Error fetching activities:", error);
    }
  }

  loginForm.addEventListener("submit", async (event) => {
    event.preventDefault();
    const username = document.getElementById("username").value;
    const password = document.getElementById("password").value;

    const response = await fetch("/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });

    const result = await response.json();
    if (!response.ok) {
      showMessage(result.detail || "Login failed", "error");
      return;
    }

    authToken = result.token;
    localStorage.setItem("authToken", authToken);
    currentUser = result.user;
    updateAuthUi();
    loginForm.reset();
    showMessage(`Welcome ${currentUser.username}`, "success");
    await fetchActivities();
    await fetchDashboard();
  });

  logoutBtn.addEventListener("click", async () => {
    if (authToken) {
      await fetch("/auth/logout", { method: "POST", headers: authHeaders() });
    }
    authToken = "";
    currentUser = null;
    localStorage.removeItem("authToken");
    updateAuthUi();
    await fetchActivities();
    showMessage("Logged out", "info");
  });

  async function init() {
    await fetchCurrentUser();
    await fetchActivities();
    await fetchDashboard();
  }

  init();
});
