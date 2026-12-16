import { apiFetch, requireAuth } from "./api.js";
import {
  confirmDialog,
  el,
  initFormValidation,
  renderAppShell,
  showAlert,
  showToast,
  withButtonLoading,
} from "./ui.js";

let currentCampaign = null;
let savedCampaignId = null;
let campaignAttempt = 0;

function renderBullets(targetId, items) {
  const ul = document.getElementById(targetId);
  ul.replaceChildren(
    ...(items || []).map((txt) => el("li", { className: "mb-1", text: txt }))
  );
}

function renderCampaignOutput() {
  const emptyEl = document.getElementById("camp-empty");
  const outEl = document.getElementById("camp-output");
  const badgesEl = document.getElementById("camp-badges");
  const noticeEl = document.getElementById("camp-mode-notice");
  const deleteBtn = document.getElementById("btn-camp-delete");
  const saveBtn = document.getElementById("btn-camp-save");

  if (!currentCampaign) {
    emptyEl.classList.remove("d-none");
    outEl.classList.add("d-none");
    badgesEl.replaceChildren();
    return;
  }

  emptyEl.classList.add("d-none");
  outEl.classList.remove("d-none");

  const sourceBadge = currentCampaign.model
    ? el("span", {
        className: "mu-badge mu-badge-green",
        text: `Groq AI · ${currentCampaign.model}`,
      })
    : savedCampaignId
      ? el("span", { className: "mu-badge mu-badge-neutral", text: "Saved Campaign" })
      : null;

  const platformLabel =
    (currentCampaign.suggested_platforms || []).length > 0
      ? currentCampaign.suggested_platforms.join(", ")
      : currentCampaign.platform || "Instagram";

  const badges = [
    sourceBadge,
    el("span", { className: "mu-badge mu-badge-green", text: platformLabel }),
    el("span", { className: "mu-badge mu-badge-orange", text: currentCampaign.duration || "7 days" }),
    el("span", { className: "mu-badge mu-badge-neutral", text: currentCampaign.status || "Draft" }),
  ].filter(Boolean);

  badgesEl.replaceChildren(...badges);

  if (currentCampaign.notice) {
    noticeEl.className = savedCampaignId
      ? "alert alert-info py-2 px-3 small mb-3"
      : "alert alert-success py-2 px-3 small mb-3";
    noticeEl.textContent = currentCampaign.notice;
    noticeEl.classList.remove("d-none");
  } else {
    noticeEl.classList.add("d-none");
  }

  document.getElementById("out-camp-name").textContent = currentCampaign.campaign_name;
  document.getElementById("out-camp-obj").textContent = `Objective: ${currentCampaign.objective}`;
  document.getElementById("out-camp-budget").textContent = `Budget: ₹${Number(currentCampaign.budget).toLocaleString()}`;
  document.getElementById("out-camp-audience").textContent = `Target Audience: ${currentCampaign.target_audience}`;
  const datesEl = document.getElementById("out-camp-dates");
  if (datesEl) {
    datesEl.textContent =
      currentCampaign.start_date && currentCampaign.end_date
        ? `Schedule: ${currentCampaign.start_date} to ${currentCampaign.end_date}`
        : "";
  }
  document.getElementById("out-camp-strategy").textContent = currentCampaign.description || currentCampaign.strategy;

  renderBullets("out-camp-ideas", currentCampaign.promotional_ideas);
  renderBullets("out-camp-activities", currentCampaign.suggested_activities);
  renderBullets("out-camp-messages", currentCampaign.promotional_messages);
  renderBullets("out-camp-outcomes", currentCampaign.expected_outcomes);

  const breakdown = currentCampaign.budget_breakdown || [];
  const totalAllocated = breakdown.reduce((acc, b) => acc + Number(b.amount || 0), 0);
  document.getElementById("out-budget-sum").textContent = `Allocated: ₹${totalAllocated.toLocaleString()} / ₹${Number(currentCampaign.budget).toLocaleString()}`;

  const tbody = document.getElementById("out-budget-rows");
  tbody.replaceChildren(
    ...breakdown.map((row) =>
      el("tr", {}, [
        el("td", { className: "fw-medium small", text: row.item }),
        el("td", { className: "small", text: `₹${Number(row.amount).toLocaleString()}` }),
        el("td", { className: "small text-muted", text: row.percentage != null ? `${row.percentage}%` : "-" }),
        el("td", { className: "small text-secondary", text: row.purpose }),
      ])
    )
  );

  const timelineEl = document.getElementById("out-camp-timeline");
  timelineEl.replaceChildren(
    ...(currentCampaign.timeline || []).map((step) =>
      el("div", { className: "border rounded-3 p-2 px-3 bg-white" }, [
        el("div", { className: "d-flex justify-content-between align-items-center mb-1" }, [
          el("span", { className: "fw-semibold small", style: "color: var(--mu-primary);", text: step.phase }),
          el("span", { className: "mu-badge mu-badge-neutral", text: step.focus }),
        ]),
        el("div", { className: "small text-secondary", text: step.activities }),
      ])
    )
  );

  deleteBtn.classList.toggle("d-none", !savedCampaignId);
  saveBtn.querySelector("span").textContent = savedCampaignId ? "Update Saved Campaign" : "Save Campaign";
}

function toggleEditMode(editing) {
  document.getElementById("camp-read-view").classList.toggle("d-none", editing);
  document.getElementById("camp-edit-form").classList.toggle("d-none", !editing);
  if (editing && currentCampaign) {
    document.getElementById("edit-camp-name").value = currentCampaign.campaign_name || "";
    document.getElementById("edit-camp-status").value = currentCampaign.status || "Draft";
    document.getElementById("edit-camp-obj").value = currentCampaign.objective || "";
    document.getElementById("edit-camp-strategy").value = currentCampaign.strategy || "";
    document.getElementById("edit-camp-ideas").value = (currentCampaign.promotional_ideas || []).join("\n");
    document.getElementById("edit-camp-messages").value = (currentCampaign.promotional_messages || []).join("\n");
  }
}

async function runCampaignGeneration(btn, { isRegenerate = false } = {}) {
  const form = document.getElementById("campaign-generate-form");
  showAlert("campaign-alert", "");

  if (!form.checkValidity()) {
    form.reportValidity();
    form.querySelector(":invalid")?.focus();
    return;
  }

  campaignAttempt = isRegenerate ? campaignAttempt + 1 : 0;

  const payload = {
    campaign_name: document.getElementById("campaign_name").value.trim(),
    objective: document.getElementById("objective").value.trim(),
    product_or_service: document.getElementById("product_or_service").value.trim(),
    target_audience: document.getElementById("target_audience").value.trim(),
    budget: Number(document.getElementById("budget").value),
    duration: document.getElementById("duration").value.trim(),
    platform: document.getElementById("platform").value,
    regenerate: isRegenerate,
    variation_seed: campaignAttempt,
  };

  try {
    await withButtonLoading(btn, "Generating Campaign...", async () => {
      const res = await apiFetch("/api/campaigns/generate", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      currentCampaign = { ...res.generated_campaign, status: "Draft" };
      savedCampaignId = null;
      toggleEditMode(false);
      renderCampaignOutput();
      showToast(`Generated AI marketing campaign via ${currentCampaign.model || "Groq"}!`);
    });
  } catch (err) {
    showAlert("campaign-alert", err.message);
  }
}

async function loadSavedCampaigns() {
  const listEl = document.getElementById("saved-campaigns-list");
  try {
    const res = await apiFetch("/api/campaigns");
    const items = res.campaigns || [];
    listEl.replaceChildren();

    if (items.length === 0) {
      listEl.appendChild(
        el("div", { className: "col-12" }, [
          el("div", { className: "mu-empty-state py-4" }, [
            el("p", { className: "small text-secondary mb-0", text: "No saved campaigns yet. Generate a campaign above and save it." }),
          ]),
        ])
      );
      return;
    }

    items.forEach((camp) => {
      listEl.appendChild(
        el("div", { className: "col-md-6 col-xl-4" }, [
          el("div", { className: "border rounded-4 p-3 h-100 d-flex flex-column bg-white" }, [
            el("div", { className: "d-flex justify-content-between align-items-center gap-2 mb-2" }, [
              el("span", { className: "mu-badge mu-badge-green", text: camp.status || "Draft" }),
              el("span", { className: "mu-badge mu-badge-orange", text: `₹${Number(camp.budget).toLocaleString()} · ${camp.duration}` }),
            ]),
            el("h3", { className: "h6 mb-1", text: camp.campaign_name }),
            el("p", { className: "small text-secondary mb-3 flex-grow-1", text: camp.objective }),
            el("div", { className: "d-flex gap-2" }, [
              el("button", {
                type: "button",
                className: "btn btn-soft btn-sm flex-grow-1",
                text: "View / Edit",
                onClick: () => {
                  currentCampaign = { ...camp, notice: "Loaded saved campaign from database." };
                  savedCampaignId = camp.id;
                  toggleEditMode(false);
                  renderCampaignOutput();
                  window.scrollTo({ top: 0, behavior: "smooth" });
                },
              }),
              el("button", {
                type: "button",
                className: "btn btn-outline-danger btn-sm",
                "aria-label": `Delete ${camp.campaign_name}`,
                onClick: async () => {
                  const ok = await confirmDialog({
                    title: "Delete saved campaign?",
                    message: `Delete "${camp.campaign_name}" permanently?`,
                  });
                  if (!ok) return;
                  try {
                    await apiFetch(`/api/campaigns/${camp.id}`, { method: "DELETE" });
                    if (savedCampaignId === camp.id) {
                      currentCampaign = null;
                      savedCampaignId = null;
                      renderCampaignOutput();
                    }
                    showToast("Campaign deleted.");
                    await loadSavedCampaigns();
                  } catch (err) {
                    showToast(err.message, "error");
                  }
                },
              }, [el("i", { className: "bi bi-trash", "aria-hidden": "true" })]),
            ]),
          ]),
        ])
      );
    });
  } catch (err) {
    listEl.replaceChildren(
      el("div", { className: "col-12 text-danger small", text: err.message })
    );
  }
}

async function init() {
  const session = await requireAuth();
  if (!session) return;

  renderAppShell({
    activePage: "campaign-studio",
    pageTitle: "AI Campaign Studio",
    session,
  });

  const biz = session.business;
  if (biz) {
    document.getElementById("camp-biz-note").textContent = `Context: ${biz.business_name} (${biz.location})`;
    document.getElementById("target_audience").value = biz.target_audience || "";
    const firstProd = (biz.products_services || "").split(",")[0]?.trim();
    if (firstProd) document.getElementById("product_or_service").value = firstProd;
  } else {
    showAlert("campaign-alert", "Please complete your Business Profile first before generating live AI campaigns.", "warning");
  }

  const form = document.getElementById("campaign-generate-form");
  initFormValidation(form);
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    await runCampaignGeneration(document.getElementById("generate-campaign-btn"), { isRegenerate: false });
  });

  document.getElementById("btn-camp-regen").addEventListener("click", async (e) => {
    await runCampaignGeneration(e.currentTarget, { isRegenerate: true });
  });

  document.getElementById("btn-camp-edit").addEventListener("click", () => toggleEditMode(true));
  document.getElementById("cancel-camp-edit-btn").addEventListener("click", () => toggleEditMode(false));

  document.getElementById("camp-edit-form").addEventListener("submit", (e) => {
    e.preventDefault();
    if (!currentCampaign) return;
    currentCampaign = {
      ...currentCampaign,
      campaign_name: document.getElementById("edit-camp-name").value.trim(),
      status: document.getElementById("edit-camp-status").value,
      objective: document.getElementById("edit-camp-obj").value.trim(),
      strategy: document.getElementById("edit-camp-strategy").value.trim(),
      promotional_ideas: document
        .getElementById("edit-camp-ideas")
        .value.split("\n")
        .map((s) => s.trim())
        .filter(Boolean),
      promotional_messages: document
        .getElementById("edit-camp-messages")
        .value.split("\n")
        .map((s) => s.trim())
        .filter(Boolean),
    };
    toggleEditMode(false);
    renderCampaignOutput();
    showToast("Edits applied. Click Save Campaign to persist.");
  });

  document.getElementById("btn-camp-save").addEventListener("click", async (e) => {
    if (!currentCampaign) return;
    const btn = e.currentTarget;
    const payload = {
      campaign_name: currentCampaign.campaign_name,
      objective: currentCampaign.objective,
      product_or_service: currentCampaign.product_or_service || "",
      target_audience: currentCampaign.target_audience,
      description: currentCampaign.description || currentCampaign.strategy,
      budget: Number(currentCampaign.budget),
      duration: currentCampaign.duration,
      platform: currentCampaign.platform || "Instagram",
      suggested_platforms: currentCampaign.suggested_platforms || [currentCampaign.platform || "Instagram"],
      start_date: currentCampaign.start_date || null,
      end_date: currentCampaign.end_date || null,
      strategy: currentCampaign.strategy,
      promotional_ideas: currentCampaign.promotional_ideas || [],
      suggested_activities: currentCampaign.suggested_activities || [],
      budget_breakdown: currentCampaign.budget_breakdown || [],
      timeline: currentCampaign.timeline || [],
      promotional_messages: currentCampaign.promotional_messages || [],
      expected_outcomes: currentCampaign.expected_outcomes || [],
      status: currentCampaign.status || "Draft",
    };

    try {
      await withButtonLoading(btn, "Saving...", async () => {
        if (savedCampaignId) {
          const res = await apiFetch(`/api/campaigns/${savedCampaignId}`, {
            method: "PUT",
            body: JSON.stringify(payload),
          });
          currentCampaign = { ...currentCampaign, ...res.campaign };
          showToast("Campaign updated!");
        } else {
          const res = await apiFetch("/api/campaigns", {
            method: "POST",
            body: JSON.stringify(payload),
          });
          savedCampaignId = res.campaign.id;
          currentCampaign = { ...currentCampaign, ...res.campaign };
          showToast("Campaign saved!");
        }
        renderCampaignOutput();
        await loadSavedCampaigns();
      });
    } catch (err) {
      showAlert("campaign-alert", err.message);
    }
  });

  document.getElementById("btn-camp-delete").addEventListener("click", async () => {
    if (!savedCampaignId) return;
    const ok = await confirmDialog({
      title: "Delete saved campaign?",
      message: `Are you sure you want to delete "${currentCampaign?.campaign_name}"?`,
    });
    if (!ok) return;
    try {
      await apiFetch(`/api/campaigns/${savedCampaignId}`, { method: "DELETE" });
      currentCampaign = null;
      savedCampaignId = null;
      renderCampaignOutput();
      showToast("Campaign deleted.");
      await loadSavedCampaigns();
    } catch (err) {
      showAlert("campaign-alert", err.message);
    }
  });

  await loadSavedCampaigns();
}

init();
