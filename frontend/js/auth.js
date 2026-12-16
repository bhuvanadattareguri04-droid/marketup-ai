import { apiFetch, setSession } from "./api.js";
import {
  initFormValidation,
  initPasswordToggle,
  showAlert,
  withButtonLoading,
} from "./ui.js";

const params = new URLSearchParams(window.location.search);
if (params.get("reason") === "session_expired") {
  showAlert("auth-alert", "Your session expired. Please sign in again.", "warning");
}

initPasswordToggle("toggle-pw", "password");
initPasswordToggle("toggle-confirm-pw", "confirm_password");

// Registration flow
const registerForm = document.getElementById("register-form");
if (registerForm) {
  initFormValidation(registerForm);
  const pw = document.getElementById("password");
  const confirmPw = document.getElementById("confirm_password");

  const syncMatch = () => {
    if (confirmPw.value && pw.value !== confirmPw.value) {
      confirmPw.setCustomValidity("Passwords do not match.");
    } else {
      confirmPw.setCustomValidity("");
    }
  };
  pw?.addEventListener("input", syncMatch);
  confirmPw?.addEventListener("input", syncMatch);

  registerForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    syncMatch();
    showAlert("auth-alert", "");

    if (!registerForm.checkValidity()) {
      registerForm.reportValidity();
      const firstInvalid = registerForm.querySelector(":invalid");
      firstInvalid?.focus();
      return;
    }

    const submitBtn = document.getElementById("register-submit");
    try {
      await withButtonLoading(submitBtn, "Creating account...", async () => {
        const res = await apiFetch("/api/auth/register", {
          method: "POST",
          body: JSON.stringify({
            full_name: document.getElementById("full_name").value.trim(),
            email: document.getElementById("email").value.trim(),
            password: pw.value,
            confirm_password: confirmPw.value,
          }),
        });
        setSession(res);
        window.location.href = "business-profile.html?onboarding=1";
      });
    } catch (err) {
      showAlert("auth-alert", err.message);
    }
  });
}

// Login flow
const loginForm = document.getElementById("login-form");
if (loginForm) {
  initFormValidation(loginForm);
  loginForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    showAlert("auth-alert", "");

    if (!loginForm.checkValidity()) {
      loginForm.reportValidity();
      const firstInvalid = loginForm.querySelector(":invalid");
      firstInvalid?.focus();
      return;
    }

    const submitBtn = document.getElementById("login-submit");
    try {
      await withButtonLoading(submitBtn, "Signing in...", async () => {
        const res = await apiFetch("/api/auth/login", {
          method: "POST",
          body: JSON.stringify({
            email: document.getElementById("email").value.trim(),
            password: document.getElementById("password").value,
          }),
        });
        setSession(res);
        window.location.href = res.has_business_profile
          ? "dashboard.html"
          : "business-profile.html?onboarding=1";
      });
    } catch (err) {
      showAlert("auth-alert", err.message);
    }
  });
}
