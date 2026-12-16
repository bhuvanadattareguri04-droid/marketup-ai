import { apiFetch, requireAuth } from "./api.js";
import {
  initFormValidation,
  renderAppShell,
  showAlert,
  showToast,
  withButtonLoading,
} from "./ui.js";

let hasExistingBusiness = false;

async function init() {
  const session = await requireAuth();
  if (!session) return;

  renderAppShell({
    activePage: "business-profile",
    pageTitle: "Business Profile",
    session,
  });

  const form = document.getElementById("business-profile-form");
  initFormValidation(form);

  const params = new URLSearchParams(window.location.search);
  if (params.get("onboarding") === "1") {
    showAlert(
      "profile-alert",
      "Welcome to MarketUp AI! Complete your Business Profile so AI Content & Campaign Studios know your brand.",
      "success"
    );
  }

  try {
    const res = await apiFetch("/api/business");
    const biz = res?.business;
    if (biz) {
      hasExistingBusiness = true;
      document.getElementById("profile-heading").textContent = "Edit Your Business Profile";
      document.getElementById("business_name").value = biz.business_name || "";
      document.getElementById("category").value = biz.category || "";
      document.getElementById("description").value = biz.description || "";
      document.getElementById("products_services").value = biz.products_services || "";
      document.getElementById("target_audience").value = biz.target_audience || "";
      document.getElementById("location").value = biz.location || "";

      const voiceSelect = document.getElementById("brand_voice");
      if (biz.brand_voice) {
        const exists = Array.from(voiceSelect.options).some((o) => o.value === biz.brand_voice);
        if (!exists) {
          const opt = document.createElement("option");
          opt.value = biz.brand_voice;
          opt.textContent = biz.brand_voice;
          voiceSelect.appendChild(opt);
        }
        voiceSelect.value = biz.brand_voice;
      }

      const selectedPlats = new Set(biz.platforms || []);
      document.querySelectorAll("input[name='platforms']").forEach((cb) => {
        cb.checked = selectedPlats.has(cb.value);
      });
    }
  } catch (err) {
    showAlert("profile-alert", err.message);
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    showAlert("profile-alert", "");
    const platError = document.getElementById("platform-error");
    platError.classList.add("d-none");

    const platforms = Array.from(
      document.querySelectorAll("input[name='platforms']:checked")
    ).map((cb) => cb.value);

    if (!form.checkValidity()) {
      form.reportValidity();
      form.querySelector(":invalid")?.focus();
      return;
    }

    if (platforms.length === 0) {
      platError.classList.remove("d-none");
      document.getElementById("plat-ig")?.focus();
      return;
    }

    const payload = {
      business_name: document.getElementById("business_name").value.trim(),
      category: document.getElementById("category").value.trim(),
      description: document.getElementById("description").value.trim(),
      products_services: document.getElementById("products_services").value.trim(),
      target_audience: document.getElementById("target_audience").value.trim(),
      location: document.getElementById("location").value.trim(),
      brand_voice: document.getElementById("brand_voice").value,
      platforms,
    };

    const btn = document.getElementById("save-profile-btn");
    try {
      await withButtonLoading(btn, "Saving profile...", async () => {
        const method = hasExistingBusiness ? "PUT" : "POST";
        await apiFetch("/api/business", {
          method,
          body: JSON.stringify(payload),
        });
        hasExistingBusiness = true;
        showToast("Business profile saved successfully!");
        showAlert("profile-alert", "Business profile updated! AI tools will now use this context.", "success");
      });
    } catch (err) {
      showAlert("profile-alert", err.message);
    }
  });
}

init();
