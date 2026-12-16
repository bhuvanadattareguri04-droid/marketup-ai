import { apiFetch, requireAuth } from "./api.js";
import {
  confirmDialog,
  el,
  formatPlainDate,
  getTodayPlainISO,
  renderAppShell,
  showAlert,
  showToast,
  wireDialogBackdropDismiss,
  withButtonLoading,
} from "./ui.js";

let plans = [];
let savedContents = [];
let draftWeeklyItems = [];
let viewMode = "month"; // "month" | "week"
let cursorDate = getTodayPlainISO();
let editingPlanId = null;

// Pure YYYY-MM-DD calendar helpers (no UTC timezone drift)
function parseYMD(ymd) {
  const [y, m, d] = ymd.split("-").map(Number);
  return { y, m, d };
}

function toYMD(y, m, d) {
  return `${y}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
}

function daysInMonth(y, m) {
  return new Date(Date.UTC(y, m, 0)).getUTCDate();
}

function addDaysYMD(ymd, delta) {
  const { y, m, d } = parseYMD(ymd);
  const dt = new Date(Date.UTC(y, m - 1, d + delta));
  return toYMD(dt.getUTCFullYear(), dt.getUTCMonth() + 1, dt.getUTCDate());
}

function weekdayMondayFirst(ymd) {
  const { y, m, d } = parseYMD(ymd);
  const dt = new Date(Date.UTC(y, m - 1, d));
  return (dt.getUTCDay() + 6) % 7; // Mon=0 .. Sun=6
}

function getMondayOfWeek(ymd) {
  return addDaysYMD(ymd, -weekdayMondayFirst(ymd));
}

function renderCalendar() {
  const grid = document.getElementById("calendar-grid");
  const label = document.getElementById("calendar-period-label");
  const todayISO = getTodayPlainISO();

  const plansByDate = new Map();
  for (const item of plans) {
    const key = item.scheduled_date;
    if (!plansByDate.has(key)) plansByDate.set(key, []);
    plansByDate.get(key).push(item);
  }

  const cells = [];
  const { y, m } = parseYMD(cursorDate);
  const monthNames = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
  ];

  if (viewMode === "week") {
    const monday = getMondayOfWeek(cursorDate);
    const sunday = addDaysYMD(monday, 6);
    label.textContent = `${formatPlainDate(monday)} – ${formatPlainDate(sunday)}`;
    for (let i = 0; i < 7; i++) {
      cells.push({ date: addDaysYMD(monday, i), outside: false });
    }
  } else {
    label.textContent = `${monthNames[m - 1]} ${y}`;
    const firstOfMonth = toYMD(y, m, 1);
    const leadDays = weekdayMondayFirst(firstOfMonth);
    const totalDays = daysInMonth(y, m);
    const startGrid = addDaysYMD(firstOfMonth, -leadDays);
    const totalCells = leadDays + totalDays > 35 ? 42 : 35;

    for (let i = 0; i < totalCells; i++) {
      const dateStr = addDaysYMD(startGrid, i);
      const cellMonth = parseYMD(dateStr).m;
      cells.push({ date: dateStr, outside: cellMonth !== m });
    }
  }

  grid.replaceChildren();
  cells.forEach(({ date, outside }) => {
    const { d } = parseYMD(date);
    const dayItems = plansByDate.get(date) || [];

    const cell = el(
      "div",
      {
        className: `mu-calendar-cell ${outside ? "is-outside" : ""} ${
          date === todayISO ? "is-today" : ""
        }`,
      },
      [
        el("div", { className: "mu-calendar-date" }, [
          el("span", { text: viewMode === "week" ? formatPlainDate(date) : String(d) }),
          el(
            "button",
            {
              type: "button",
              className: "btn btn-link p-0 text-muted text-decoration-none",
              style: "font-size:0.8rem;",
              "aria-label": `Add post on ${date}`,
              onClick: () => openPostDialog({ scheduled_date: date }),
            },
            [el("i", { className: "bi bi-plus-circle", "aria-hidden": "true" })]
          ),
        ]),
        ...dayItems.map((p) =>
          el(
            "button",
            {
              type: "button",
              className: `mu-calendar-pill status-${p.status || "Planned"}`,
              onClick: () => openPostDialog(p),
            },
            [
              el("div", { className: "fw-semibold text-truncate", text: p.title }),
              el("div", {
                className: "text-muted text-truncate",
                style: "font-size:0.68rem;",
                text: `${p.platform || "Social"} · ${p.status}`,
              }),
            ]
          )
        ),
      ]
    );
    grid.appendChild(cell);
  });
}

function renderList() {
  const listEl = document.getElementById("planner-list");
  const filterStatus = document.getElementById("status-filter").value;
  const visible = plans.filter((p) => !filterStatus || p.status === filterStatus);

  listEl.replaceChildren();
  if (visible.length === 0) {
    listEl.appendChild(
      el("div", { className: "mu-empty-state py-4" }, [
        el("p", {
          className: "small text-secondary mb-2",
          text: plans.length
            ? "No posts match this status filter."
            : "No posts scheduled yet. Generate a weekly AI plan or add a post manually.",
        }),
      ])
    );
    return;
  }

  visible.forEach((item) => {
    const statusBadgeClass =
      item.status === "Completed"
        ? "mu-badge-green"
        : item.status === "Draft"
          ? "mu-badge-neutral"
          : "mu-badge-orange";

    const row = el("div", { className: "border rounded-3 p-3 bg-white d-flex flex-wrap justify-content-between align-items-center gap-3" }, [
      el("div", { className: "flex-grow-1", style: "min-width: 240px;" }, [
        el("div", { className: "d-flex flex-wrap align-items-center gap-2 mb-1" }, [
          el("span", { className: `mu-badge ${statusBadgeClass}`, text: item.status }),
          el("span", { className: "mu-badge mu-badge-neutral", text: item.platform || "Instagram" }),
          el("span", { className: "small text-muted", text: formatPlainDate(item.scheduled_date) }),
        ]),
        el("div", { className: "fw-semibold", text: item.title }),
        el("div", { className: "small text-secondary", text: item.description }),
        (item.hashtags || []).length
          ? el(
              "div",
              { className: "d-flex flex-wrap gap-1 mt-1" },
              (item.hashtags || []).map((t) => el("span", { className: "mu-tag-chip", text: t }))
            )
          : null,
      ]),
      el("div", { className: "d-flex align-items-center gap-2" }, [
        el(
          "select",
          {
            className: "form-select form-select-sm",
            style: "width:auto; min-height: 36px;",
            "aria-label": `Change status for ${item.title}`,
            onChange: async (e) => {
              const nextStatus = e.target.value;
              try {
                const res = await apiFetch(`/api/planner/${item.id}`, {
                  method: "PUT",
                  body: JSON.stringify({ status: nextStatus }),
                });
                plans = plans.map((p) => (p.id === item.id ? res.plan_item : p));
                renderCalendar();
                renderList();
                showToast(`Status updated to ${nextStatus}.`);
              } catch (err) {
                showToast(err.message, "error");
              }
            },
          },
          ["Planned", "Completed", "Draft"].map((st) =>
            el("option", { value: st, selected: item.status === st, text: st })
          )
        ),
        el(
          "button",
          {
            type: "button",
            className: "btn btn-soft btn-sm",
            "aria-label": `Edit ${item.title}`,
            onClick: () => openPostDialog(item),
          },
          [el("i", { className: "bi bi-pencil", "aria-hidden": "true" })]
        ),
        el(
          "button",
          {
            type: "button",
            className: "btn btn-outline-danger btn-sm",
            "aria-label": `Delete ${item.title}`,
            onClick: () => deletePlanItem(item),
          },
          [el("i", { className: "bi bi-trash", "aria-hidden": "true" })]
        ),
      ]),
    ]);
    listEl.appendChild(row);
  });
}

function renderDraftWeeklyPlan(generated) {
  const section = document.getElementById("ai-plan-preview");
  const cardsEl = document.getElementById("ai-plan-cards");
  const noticeEl = document.getElementById("ai-plan-notice");

  draftWeeklyItems = (generated?.items || []).map((item) => ({ ...item }));
  noticeEl.className = "small fw-semibold text-success mb-0";
  noticeEl.textContent = generated?.notice || "";
  section.classList.remove("d-none");
  cardsEl.replaceChildren();

  draftWeeklyItems.forEach((item, idx) => {
    const titleInput = el("input", {
      type: "text",
      className: "form-control form-control-sm mb-2",
      value: item.title,
      "aria-label": `Day ${idx + 1} title`,
      onInput: (e) => {
        draftWeeklyItems[idx].title = e.target.value;
      },
    });
    const descInput = el("textarea", {
      className: "form-control form-control-sm mb-2",
      rows: 2,
      "aria-label": `Day ${idx + 1} description`,
      onInput: (e) => {
        draftWeeklyItems[idx].description = e.target.value;
      },
    });
    descInput.value = item.description;

    const dateInput = el("input", {
      type: "date",
      className: "form-control form-control-sm",
      value: item.scheduled_date,
      "aria-label": `Day ${idx + 1} date`,
      onChange: (e) => {
        draftWeeklyItems[idx].scheduled_date = e.target.value;
      },
    });

    const card = el("div", { className: "col-md-6 col-xl-4" }, [
      el("div", { className: "border rounded-4 p-3 h-100 bg-white" }, [
        el("div", { className: "d-flex justify-content-between align-items-center mb-2" }, [
          el("span", { className: "mu-badge mu-badge-green", text: item.platform }),
          el("span", { className: "small text-muted", text: item.content_type || "Post" }),
        ]),
        titleInput,
        descInput,
        dateInput,
      ]),
    ]);
    cardsEl.appendChild(card);
  });
}

function openPostDialog(item = null) {
  const dialog = document.getElementById("post-dialog");
  const titleHeading = document.getElementById("post-dialog-title");
  const deleteBtn = document.getElementById("delete-post-btn");

  const isExisting = Boolean(item && item.id);
  editingPlanId = isExisting ? item.id : null;
  titleHeading.textContent = isExisting ? "Edit Scheduled Post" : "Add Post to Planner";
  deleteBtn.classList.toggle("d-none", !isExisting);

  document.getElementById("post-saved-content").value = item?.content_id || "";
  document.getElementById("post-title").value = item?.title || "";
  document.getElementById("post-description").value = item?.description || "";
  document.getElementById("post-hashtags").value = (item?.hashtags || []).join(" ");
  document.getElementById("post-date").value = item?.scheduled_date || getTodayPlainISO();
  document.getElementById("post-platform").value = item?.platform || "Instagram";
  document.getElementById("post-status").value = item?.status || "Planned";

  dialog.showModal();
}

async function deletePlanItem(item) {
  const ok = await confirmDialog({
    title: "Delete scheduled post?",
    message: `Remove "${item.title}" from your content planner?`,
  });
  if (!ok) return;

  try {
    await apiFetch(`/api/planner/${item.id}`, { method: "DELETE" });
    plans = plans.filter((p) => p.id !== item.id);
    renderCalendar();
    renderList();
    showToast("Scheduled post deleted.");
  } catch (err) {
    showAlert("planner-alert", err.message);
  }
}

async function loadPlannerData() {
  const [planRes, contentRes] = await Promise.all([
    apiFetch("/api/planner"),
    apiFetch("/api/content"),
  ]);
  plans = planRes.plan_items || [];
  savedContents = contentRes.contents || [];

  const selectEl = document.getElementById("post-saved-content");
  selectEl.replaceChildren(
    el("option", { value: "", text: "-- Write custom post or choose saved content --" }),
    ...savedContents.map((c) =>
      el("option", { value: c.id, text: `[${c.platform}] ${c.title}` })
    )
  );

  renderCalendar();
  renderList();
}

async function init() {
  const session = await requireAuth();
  if (!session) return;

  renderAppShell({
    activePage: "content-planner",
    pageTitle: "Smart Content Planner",
    session,
  });

  const postDialog = document.getElementById("post-dialog");
  const aiDialog = document.getElementById("ai-plan-dialog");
  wireDialogBackdropDismiss(postDialog);
  wireDialogBackdropDismiss(aiDialog);
  postDialog.addEventListener("close", () => {
    postDialog.returnValue = "";
  });
  aiDialog.addEventListener("close", () => {
    aiDialog.returnValue = "";
  });

  document.getElementById("close-post-dialog").addEventListener("click", () => postDialog.close());
  document.getElementById("cancel-post-dialog").addEventListener("click", () => postDialog.close());
  document.getElementById("close-ai-plan-dialog").addEventListener("click", () => aiDialog.close());
  document.getElementById("cancel-ai-plan-dialog").addEventListener("click", () => aiDialog.close());

  // Selecting saved content auto-populates post title, description, hashtags, platform
  document.getElementById("post-saved-content").addEventListener("change", (e) => {
    const selected = savedContents.find((c) => c.id === e.target.value);
    if (!selected) return;
    document.getElementById("post-title").value = selected.title;
    document.getElementById("post-description").value = selected.caption;
    document.getElementById("post-hashtags").value = (selected.hashtags || []).join(" ");
    document.getElementById("post-platform").value = selected.platform || "Instagram";
  });

  document.getElementById("open-add-post-btn").addEventListener("click", () => openPostDialog());

  document.getElementById("open-ai-plan-btn").addEventListener("click", () => {
    document.getElementById("plan-week-start").value = getMondayOfWeek(cursorDate);
    aiDialog.showModal();
  });

  document.getElementById("post-dialog-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const btn = document.getElementById("save-post-btn");
    const contentId = document.getElementById("post-saved-content").value || null;
    const rawTags = document.getElementById("post-hashtags").value;
    const hashtags = rawTags
      .split(/[\s,]+/)
      .map((t) => t.trim())
      .filter(Boolean)
      .map((t) => (t.startsWith("#") ? t : `#${t.replace(/^#+/, "")}`));

    const payload = {
      content_id: contentId,
      title: document.getElementById("post-title").value.trim(),
      description: document.getElementById("post-description").value.trim(),
      hashtags,
      scheduled_date: document.getElementById("post-date").value,
      platform: document.getElementById("post-platform").value,
      status: document.getElementById("post-status").value,
    };

    try {
      await withButtonLoading(btn, "Saving...", async () => {
        if (editingPlanId) {
          const res = await apiFetch(`/api/planner/${editingPlanId}`, {
            method: "PUT",
            body: JSON.stringify(payload),
          });
          plans = plans.map((p) => (p.id === editingPlanId ? res.plan_item : p));
          showToast("Scheduled post updated!");
        } else {
          const res = await apiFetch("/api/planner", {
            method: "POST",
            body: JSON.stringify(payload),
          });
          plans.push(res.plan_item);
          showToast("Post added to planner!");
        }
        plans.sort((a, b) => a.scheduled_date.localeCompare(b.scheduled_date));
        renderCalendar();
        renderList();
        postDialog.close();
      });
    } catch (err) {
      showAlert("planner-alert", err.message);
    }
  });

  document.getElementById("delete-post-btn").addEventListener("click", async () => {
    const item = plans.find((p) => p.id === editingPlanId);
    postDialog.close();
    if (item) await deletePlanItem(item);
  });

  document.getElementById("ai-plan-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    showAlert("planner-alert", "");
    const btn = document.getElementById("submit-ai-plan-btn");
    const payload = {
      week_start: document.getElementById("plan-week-start").value || null,
      focus_goal: document.getElementById("plan-focus-goal").value.trim() || null,
    };

    try {
      await withButtonLoading(btn, "Generating...", async () => {
        const res = await apiFetch("/api/planner/generate", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        aiDialog.close();
        renderDraftWeeklyPlan(res.generated_plan);
        showToast("7-day content plan ready for review!");
      });
    } catch (err) {
      aiDialog.close();
      showAlert("planner-alert", err.message);
    }
  });

  document.getElementById("discard-ai-plan-btn").addEventListener("click", () => {
    draftWeeklyItems = [];
    document.getElementById("ai-plan-preview").classList.add("d-none");
  });

  document.getElementById("save-ai-plan-btn").addEventListener("click", async (e) => {
    if (!draftWeeklyItems.length) return;
    const btn = e.currentTarget;
    try {
      await withButtonLoading(btn, "Saving week...", async () => {
        const res = await apiFetch("/api/planner/batch", {
          method: "POST",
          body: JSON.stringify({ items: draftWeeklyItems }),
        });
        plans.push(...(res.plan_items || []));
        plans.sort((a, b) => a.scheduled_date.localeCompare(b.scheduled_date));
        draftWeeklyItems = [];
        document.getElementById("ai-plan-preview").classList.add("d-none");
        renderCalendar();
        renderList();
        showToast(`Saved ${res.count} posts to your calendar!`);
      });
    } catch (err) {
      showAlert("planner-alert", err.message);
    }
  });

  // View mode & Navigation controls
  document.getElementById("view-week-btn").addEventListener("click", () => {
    viewMode = "week";
    document.getElementById("view-week-btn").className = "btn btn-primary btn-sm";
    document.getElementById("view-month-btn").className = "btn btn-soft btn-sm";
    renderCalendar();
  });

  document.getElementById("view-month-btn").addEventListener("click", () => {
    viewMode = "month";
    document.getElementById("view-month-btn").className = "btn btn-primary btn-sm";
    document.getElementById("view-week-btn").className = "btn btn-soft btn-sm";
    renderCalendar();
  });

  document.getElementById("cal-today").addEventListener("click", () => {
    cursorDate = getTodayPlainISO();
    renderCalendar();
  });

  document.getElementById("cal-prev").addEventListener("click", () => {
    if (viewMode === "week") {
      cursorDate = addDaysYMD(cursorDate, -7);
    } else {
      const { y, m } = parseYMD(cursorDate);
      const prevM = m === 1 ? 12 : m - 1;
      const prevY = m === 1 ? y - 1 : y;
      cursorDate = toYMD(prevY, prevM, 1);
    }
    renderCalendar();
  });

  document.getElementById("cal-next").addEventListener("click", () => {
    if (viewMode === "week") {
      cursorDate = addDaysYMD(cursorDate, 7);
    } else {
      const { y, m } = parseYMD(cursorDate);
      const nextM = m === 12 ? 1 : m + 1;
      const nextY = m === 12 ? y + 1 : y;
      cursorDate = toYMD(nextY, nextM, 1);
    }
    renderCalendar();
  });

  document.getElementById("status-filter").addEventListener("change", renderList);

  try {
    await loadPlannerData();
  } catch (err) {
    showAlert("planner-alert", err.message);
  }
}

init();
