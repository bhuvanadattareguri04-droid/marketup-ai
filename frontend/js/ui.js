/**
 * Shared UI helpers: safe DOM builders, sidebar shell, dialogs, validation, and toasts.
 */

import { logout } from "./api.js";

/**
 * Safely create a DOM element without innerHTML for untrusted text.
 */
export function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  for (const [key, val] of Object.entries(attrs || {})) {
    if (val === null || val === undefined || val === false) continue;
    if (key === "className") {
      node.className = val;
    } else if (key === "text") {
      node.textContent = String(val);
    } else if (key === "dataset" && typeof val === "object") {
      for (const [dk, dv] of Object.entries(val)) {
        node.dataset[dk] = dv;
      }
    } else if (key.startsWith("on") && typeof val === "function") {
      node.addEventListener(key.slice(2).toLowerCase(), val);
    } else {
      node.setAttribute(key, val === true ? "" : String(val));
    }
  }
  const list = Array.isArray(children) ? children : [children];
  for (const child of list) {
    if (child === null || child === undefined) continue;
    if (typeof child === "string" || typeof child === "number") {
      node.appendChild(document.createTextNode(String(child)));
    } else {
      node.appendChild(child);
    }
  }
  return node;
}

/**
 * Show a non-intrusive toast notification.
 */
export function showToast(message, type = "success") {
  let container = document.getElementById("mu-toast-container");
  if (!container) {
    container = el("div", {
      id: "mu-toast-container",
      className: "mu-toast-container",
      "aria-live": "polite",
    });
    document.body.appendChild(container);
  }

  const iconClass =
    type === "error"
      ? "bi-exclamation-circle-fill text-danger"
      : type === "warning"
        ? "bi-info-circle-fill text-warning"
        : "bi-check-circle-fill text-success";

  const toast = el("div", { className: `mu-toast ${type}`, role: "status" }, [
    el("i", { className: `bi ${iconClass} mt-1`, "aria-hidden": "true" }),
    el("div", { className: "flex-grow-1", text: message }),
    el(
      "button",
      {
        type: "button",
        className: "btn-close btn-sm",
        "aria-label": "Dismiss notification",
        onClick: () => toast.remove(),
      },
      []
    ),
  ]);

  container.appendChild(toast);
  setTimeout(() => {
    toast.remove();
  }, 4500);
}

/**
 * Show inline page alert banner inside a target element id.
 */
export function showAlert(containerId, message, variant = "danger") {
  const box = document.getElementById(containerId);
  if (!box) return;
  box.replaceChildren();
  if (!message) {
    box.classList.add("d-none");
    return;
  }
  box.className = `alert alert-${variant} d-flex align-items-center gap-2 rounded-3`;
  box.setAttribute("role", "alert");
  box.append(
    el("i", {
      className:
        variant === "success"
          ? "bi bi-check-circle-fill"
          : variant === "warning"
            ? "bi bi-exclamation-triangle-fill"
            : "bi bi-exclamation-octagon-fill",
      "aria-hidden": "true",
    }),
    el("span", { text: message })
  );
  box.classList.remove("d-none");
}

/**
 * Disable submit button during async actions to prevent duplicate submits.
 */
export async function withButtonLoading(button, loadingText, asyncFn) {
  if (!button) return asyncFn();
  const originalNodes = Array.from(button.childNodes).map((n) => n.cloneNode(true));
  button.disabled = true;
  button.replaceChildren(
    el("span", {
      className: "spinner-border spinner-border-sm",
      role: "status",
      "aria-hidden": "true",
    }),
    el("span", { text: loadingText })
  );
  try {
    return await asyncFn();
  } finally {
    button.disabled = false;
    button.replaceChildren(...originalNodes);
  }
}

/**
 * Sync ARIA invalid state & fallback classes after user interaction (blur/submit/input).
 */
export function initFormValidation(formEl) {
  if (!formEl) return;
  const supportsUserInvalid = CSS.supports("selector(:user-invalid)");
  const dirty = new WeakMap();

  const syncControl = (control) => {
    if (!control.matches?.("input, select, textarea")) return;
    const isInvalid = supportsUserInvalid
      ? control.matches(":user-invalid")
      : Boolean(dirty.get(control) && !control.validity.valid);

    control.setAttribute("aria-invalid", isInvalid ? "true" : "false");
    if (!supportsUserInvalid && dirty.get(control)) {
      control.classList.toggle("user-invalid-fallback", !control.validity.valid);
      control.classList.toggle("user-valid-fallback", control.validity.valid);
    }
  };

  formEl.querySelectorAll("input, select, textarea").forEach((c) => {
    c.setAttribute("aria-invalid", "false");
  });

  formEl.addEventListener(
    "blur",
    (e) => {
      if (e.target.matches?.("input, select, textarea")) {
        dirty.set(e.target, true);
        syncControl(e.target);
      }
    },
    true
  );

  formEl.addEventListener("input", (e) => {
    if (e.target.matches?.("input, select, textarea")) {
      if (e.target.setCustomValidity) {
        // Clear previous custom validity if the control uses confirm-password matching separately
        if (e.target.dataset.clearCustomOnInput !== "false") {
          e.target.setCustomValidity("");
        }
      }
      syncControl(e.target);
    }
  });

  formEl.addEventListener(
    "invalid",
    (e) => {
      dirty.set(e.target, true);
      syncControl(e.target);
    },
    true
  );
}

/**
 * Accessible show/hide password toggle following Modern Web Guidance.
 */
export function initPasswordToggle(buttonId, inputId) {
  const btn = document.getElementById(buttonId);
  const input = document.getElementById(inputId);
  if (!btn || !input) return;

  btn.addEventListener("click", () => {
    const isHidden = input.type === "password";
    input.type = isHidden ? "text" : "password";
    btn.setAttribute("aria-pressed", isHidden ? "true" : "false");
    btn.setAttribute("aria-label", isHidden ? "Hide password" : "Show password");
    const icon = btn.querySelector("i");
    if (icon) {
      icon.className = isHidden ? "bi bi-eye-slash" : "bi bi-eye";
    }
  });
}

/**
 * Native <dialog> confirmation prompt with safe Cancel autofocus and returnValue reset.
 */
export function confirmDialog({ title, message, confirmLabel = "Delete", confirmVariant = "danger" }) {
  return new Promise((resolve) => {
    let dialog = document.getElementById("mu-confirm-dialog");
    if (!dialog) {
      dialog = el("dialog", {
        id: "mu-confirm-dialog",
        className: "mu-dialog",
        "aria-labelledby": "mu-confirm-title",
      });
      document.body.appendChild(dialog);
    }

    dialog.replaceChildren(
      el("div", { className: "mu-dialog-header" }, [
        el("h2", { id: "mu-confirm-title", className: "h5 mb-0", text: title }),
        el("button", {
          type: "button",
          className: "btn-close",
          "aria-label": "Close confirmation",
          onClick: () => dialog.close("cancel"),
        }),
      ]),
      el("div", { className: "mu-dialog-body" }, [
        el("p", { className: "mb-0 text-secondary", text: message }),
      ]),
      el("form", { method: "dialog", className: "mu-dialog-footer" }, [
        el("button", {
          type: "submit",
          value: "cancel",
          className: "btn btn-soft",
          autofocus: true,
          text: "Cancel",
        }),
        el("button", {
          type: "submit",
          value: "confirm",
          className: `btn btn-${confirmVariant}`,
          text: confirmLabel,
        }),
      ])
    );

    const onClose = () => {
      const confirmed = dialog.returnValue === "confirm";
      dialog.returnValue = "";
      dialog.removeEventListener("close", onClose);
      resolve(confirmed);
    };
    dialog.addEventListener("close", onClose);
    dialog.showModal();
  });
}

/**
 * Enable light-dismiss fallback for native <dialog closedby="any"> where unsupported.
 */
export function wireDialogBackdropDismiss(dialog) {
  if (!dialog) return;
  if (!("closedBy" in HTMLDialogElement.prototype)) {
    const outside = (e) => {
      const r = dialog.getBoundingClientRect();
      return e.clientX < r.left || e.clientX > r.right || e.clientY < r.top || e.clientY > r.bottom;
    };
    let pressedOutside = false;
    dialog.addEventListener("pointerdown", (e) => {
      pressedOutside = outside(e);
    });
    dialog.addEventListener("pointerup", (e) => {
      if (pressedOutside && outside(e)) {
        dialog.close("cancel");
      }
    });
  }
}

/**
 * Render the authenticated app sidebar and topbar.
 */
export function renderAppShell({ activePage, pageTitle, session }) {
  const sidebarEl = document.getElementById("mu-sidebar");
  const topbarEl = document.getElementById("mu-topbar");

  const navItems = [
    { href: "dashboard.html", id: "dashboard", icon: "bi-grid-1x2-fill", label: "Dashboard" },
    { href: "content-studio.html", id: "content-studio", icon: "bi-stars", label: "AI Content Studio" },
    { href: "content-planner.html", id: "content-planner", icon: "bi-calendar3", label: "Content Planner" },
    { href: "campaign-studio.html", id: "campaign-studio", icon: "bi-megaphone-fill", label: "Campaign Studio" },
    { href: "my-content.html", id: "my-content", icon: "bi-folder2-open", label: "My Content & Plans" },
    { href: "business-profile.html", id: "business-profile", icon: "bi-shop", label: "Business Profile" },
  ];

  if (sidebarEl) {
    const links = navItems.map((item) =>
      el(
        "a",
        {
          href: item.href,
          className: `mu-nav-link ${activePage === item.id ? "active" : ""}`,
        },
        [
          el("i", { className: `bi ${item.icon}`, "aria-hidden": "true" }),
          el("span", { text: item.label }),
        ]
      )
    );

    const bizName = session?.business?.business_name || "Set up business";
    const userName = session?.user?.full_name || "Business Owner";

    sidebarEl.replaceChildren(
      el("a", { href: "index.html", className: "d-flex align-items-center gap-2 mb-4 px-2" }, [
        el("img", { src: "assets/logo.svg", alt: "MarketUp AI", width: 34, height: 34 }),
        el("div", {}, [
          el("div", { className: "fw-bold fs-6 text-dark", text: "MarketUp AI" }),
          el("div", { className: "small text-muted", style: "font-size:0.74rem;", text: "Smarter Marketing" }),
        ]),
      ]),
      el("nav", { "aria-label": "Primary navigation", className: "flex-grow-1" }, links),
      el("div", { className: "border-top pt-3 mt-3 px-1" }, [
        el("div", { className: "small fw-semibold text-truncate", text: bizName }),
        el("div", { className: "small text-muted text-truncate mb-2", text: userName }),
        el(
          "button",
          {
            type: "button",
            className: "btn btn-soft btn-sm w-100",
            onClick: () => logout(),
          },
          [
            el("i", { className: "bi bi-box-arrow-right", "aria-hidden": "true" }),
            el("span", { text: "Log Out" }),
          ]
        ),
      ])
    );
  }

  if (topbarEl) {
    const bizLabel = session?.business?.business_name || "Complete Business Profile";
    const statusBadge = session?.business
      ? el("span", { className: "mu-badge mu-badge-green" }, [
          el("i", { className: "bi bi-shop", "aria-hidden": "true" }),
          el("span", { text: bizLabel }),
        ])
      : el(
          "a",
          { href: "business-profile.html", className: "mu-badge mu-badge-orange" },
          [
            el("i", { className: "bi bi-exclamation-circle", "aria-hidden": "true" }),
            el("span", { text: bizLabel }),
          ]
        );

    topbarEl.replaceChildren(
      el("div", { className: "d-flex align-items-center gap-3" }, [
        el(
          "button",
          {
            type: "button",
            className: "btn btn-soft btn-sm d-lg-none",
            "aria-label": "Toggle navigation menu",
            onClick: () => {
              document.getElementById("mu-sidebar")?.classList.toggle("open");
              document.getElementById("mu-mobile-backdrop")?.classList.toggle("open");
            },
          },
          [el("i", { className: "bi bi-list fs-5", "aria-hidden": "true" })]
        ),
        el("h1", { className: "h5 mb-0", text: pageTitle }),
      ]),
      el("div", { className: "d-flex align-items-center gap-2 flex-wrap" }, [statusBadge])
    );
  }

  const backdrop = document.getElementById("mu-mobile-backdrop");
  if (backdrop) {
    backdrop.addEventListener("click", () => {
      document.getElementById("mu-sidebar")?.classList.remove("open");
      backdrop.classList.remove("open");
    });
  }
}

/**
 * Location-agnostic YYYY-MM-DD formatting helper (uses Temporal when available, avoids Date timezone drift).
 */
export function formatPlainDate(isoDate) {
  if (!isoDate || typeof isoDate !== "string") return "";
  const match = isoDate.match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (!match) return isoDate;
  const [, y, m, d] = match;
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const monthIdx = Number(m) - 1;
  return `${months[monthIdx] || m} ${Number(d)}, ${y}`;
}

export function getTodayPlainISO() {
  const now = new Date();
  const y = now.getFullYear();
  const m = String(now.getMonth() + 1).padStart(2, "0");
  const d = String(now.getDate()).padStart(2, "0");
  return `${y}-${m}-${d}`;
}
