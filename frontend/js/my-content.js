import { apiFetch, loadAuthenticatedMediaUrl, requireAuth } from "./api.js";
import {
  confirmDialog,
  el,
  formatPlainDate,
  renderAppShell,
  showAlert,
  showToast,
  wireDialogBackdropDismiss,
  withButtonLoading,
} from "./ui.js";

let allContents = [];
let editingId = null;

function renderContents() {
  const grid = document.getElementById("content-grid");
  const query = document.getElementById("search-input").value.trim().toLowerCase();
  const plat = document.getElementById("filter-platform").value;
  const ctype = document.getElementById("filter-type").value;

  const filtered = allContents.filter((item) => {
    if (plat && item.platform !== plat) return false;
    if (ctype && item.content_type !== ctype) return false;
    if (query) {
      const hay = `${item.title} ${item.caption} ${(item.hashtags || []).join(" ")}`.toLowerCase();
      if (!hay.includes(query)) return false;
    }
    return true;
  });

  grid.replaceChildren();

  if (filtered.length === 0) {
    grid.appendChild(
      el("div", { className: "col-12" }, [
        el("div", { className: "mu-empty-state" }, [
          el("div", { className: "mu-icon-box mx-auto mb-3" }, [
            el("i", { className: "bi bi-folder2-open", "aria-hidden": "true" }),
          ]),
          el("h2", { className: "h6", text: allContents.length ? "No matching content found" : "Your content library is empty" }),
          el("p", {
            className: "small text-secondary mb-3",
            text: allContents.length
              ? "Try clearing your search or changing the platform/type filter."
              : "Generate captions, posts, or reel scripts in AI Content Studio and save them here.",
          }),
          el("a", { href: "content-studio.html", className: "btn btn-primary btn-sm", text: "Open AI Content Studio" }),
        ]),
      ])
    );
    return;
  }

  filtered.forEach((item) => {
    const thumbImg = item.image_url
      ? el("img", {
          className: "mu-content-thumb",
          alt: item.image_filename || item.title,
        })
      : null;

    if (thumbImg && item.image_url) {
      loadAuthenticatedMediaUrl(item.image_url)
        .then((url) => {
          if (url) thumbImg.src = url;
        })
        .catch(() => {
          thumbImg.closest(".mu-content-thumb-wrap")?.classList.add("d-none");
        });
    }

    const card = el("div", { className: "col-md-6 col-xl-4" }, [
      el("article", { className: "mu-card mu-card-hover p-4 h-100 d-flex flex-column" }, [
        thumbImg
          ? el("div", { className: "mu-content-thumb-wrap" }, [thumbImg])
          : null,
        el("div", { className: "d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2" }, [
          el("span", { className: "mu-badge mu-badge-green", text: item.platform }),
          el("span", { className: "mu-badge mu-badge-orange", text: item.content_type }),
          item.is_sample
            ? el("span", { className: "mu-badge mu-badge-neutral", text: "Saved Sample" })
            : null,
        ]),
        el("h2", { className: "h6 mb-2", text: item.title }),
        item.image_analysis
          ? el("div", { className: "mu-analysis-box small text-secondary mb-2" }, [
              el("strong", { text: "Image note: " }),
              el("span", { text: item.image_analysis }),
            ])
          : null,
        el("p", {
          className: "small text-secondary mb-3 flex-grow-1",
          style: "white-space: pre-line;",
          text: item.caption,
        }),
        el(
          "div",
          { className: "d-flex flex-wrap gap-1 mb-3" },
          (item.hashtags || []).map((tag) => el("span", { className: "mu-tag-chip", text: tag }))
        ),
        el("div", { className: "small p-2 rounded-3 mb-3", style: "background: var(--mu-bg);" }, [
          el("strong", { text: "CTA: " }),
          el("span", { text: item.call_to_action }),
        ]),
        el("div", { className: "d-flex justify-content-between align-items-center pt-2 border-top gap-2" }, [
          el("span", { className: "small text-muted", text: formatPlainDate(item.created_at) }),
          el("div", { className: "d-flex gap-1" }, [
            el(
              "button",
              {
                type: "button",
                className: "btn btn-soft btn-sm",
                "aria-label": `Copy ${item.title}`,
                onClick: async () => {
                  const full = `${item.title}\n\n${item.caption}\n\n${item.call_to_action}\n\n${(item.hashtags || []).join(" ")}`;
                  await navigator.clipboard.writeText(full);
                  showToast("Copied to clipboard!");
                },
              },
              [el("i", { className: "bi bi-clipboard", "aria-hidden": "true" })]
            ),
            el(
              "button",
              {
                type: "button",
                className: "btn btn-soft btn-sm",
                "aria-label": `Edit ${item.title}`,
                onClick: () => openEditDialog(item),
              },
              [el("i", { className: "bi bi-pencil", "aria-hidden": "true" })]
            ),
            el(
              "button",
              {
                type: "button",
                className: "btn btn-outline-danger btn-sm",
                "aria-label": `Delete ${item.title}`,
                onClick: () => handleDelete(item),
              },
              [el("i", { className: "bi bi-trash", "aria-hidden": "true" })]
            ),
          ]),
        ]),
      ]),
    ]);
    grid.appendChild(card);
  });
}

function openEditDialog(item) {
  editingId = item.id;
  document.getElementById("dlg-title").value = item.title || "";
  document.getElementById("dlg-platform").value = item.platform || "Instagram";
  document.getElementById("dlg-type").value = item.content_type || "Caption";
  document.getElementById("dlg-caption").value = item.caption || "";
  document.getElementById("dlg-hashtags").value = (item.hashtags || []).join(" ");
  document.getElementById("dlg-cta").value = item.call_to_action || "";
  document.getElementById("edit-content-dialog").showModal();
}

async function handleDelete(item) {
  const ok = await confirmDialog({
    title: "Delete saved content?",
    message: `Are you sure you want to remove "${item.title}"?`,
  });
  if (!ok) return;

  try {
    await apiFetch(`/api/content/${item.id}`, { method: "DELETE" });
    allContents = allContents.filter((c) => c.id !== item.id);
    renderContents();
    showToast("Content deleted.");
  } catch (err) {
    showAlert("library-alert", err.message);
  }
}

async function loadData() {
  try {
    const res = await apiFetch("/api/content");
    allContents = res.contents || [];
    renderContents();
  } catch (err) {
    showAlert("library-alert", err.message);
  }
}

async function init() {
  const session = await requireAuth();
  if (!session) return;

  renderAppShell({
    activePage: "my-content",
    pageTitle: "My Content & Plans",
    session,
  });

  const dialog = document.getElementById("edit-content-dialog");
  wireDialogBackdropDismiss(dialog);
  dialog.addEventListener("close", () => {
    dialog.returnValue = "";
  });

  document.getElementById("close-edit-dialog").addEventListener("click", () => dialog.close());
  document.getElementById("cancel-edit-dialog").addEventListener("click", () => dialog.close());

  document.getElementById("dialog-edit-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!editingId) return;
    const btn = document.getElementById("save-edit-dialog");
    const tags = document
      .getElementById("dlg-hashtags")
      .value.split(/[\s,]+/)
      .map((t) => t.trim())
      .filter(Boolean);

    const payload = {
      title: document.getElementById("dlg-title").value.trim(),
      platform: document.getElementById("dlg-platform").value,
      content_type: document.getElementById("dlg-type").value,
      caption: document.getElementById("dlg-caption").value.trim(),
      hashtags: tags,
      call_to_action: document.getElementById("dlg-cta").value.trim(),
    };

    try {
      await withButtonLoading(btn, "Saving...", async () => {
        const res = await apiFetch(`/api/content/${editingId}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        allContents = allContents.map((c) => (c.id === editingId ? res.content : c));
        renderContents();
        dialog.close();
        showToast("Content updated!");
      });
    } catch (err) {
      showAlert("library-alert", err.message);
    }
  });

  document.getElementById("search-input").addEventListener("input", renderContents);
  document.getElementById("filter-platform").addEventListener("change", renderContents);
  document.getElementById("filter-type").addEventListener("change", renderContents);

  await loadData();
}

init();
