import { apiFetch, loadAuthenticatedMediaUrl, requireAuth } from "./api.js";
import {
  confirmDialog,
  el,
  initFormValidation,
  renderAppShell,
  showAlert,
  showToast,
  withButtonLoading,
} from "./ui.js";

const MAX_IMAGE_BYTES = 5 * 1024 * 1024;
const ALLOWED_MIME_TYPES = new Set(["image/jpeg", "image/jpg", "image/png", "image/webp"]);
const ALLOWED_EXTENSIONS = /\.(jpe?g|png|webp)$/i;

let currentDraft = null;
let savedContentId = null;
let generationAttempt = 0;
let activeSession = null;

// Selected file for next image-based generation
let selectedFile = null;
let selectedLocalObjectUrl = null;
// Retained media_id when user already uploaded or loaded a saved image
let activeMediaId = null;

function parseHashtagsInput(text) {
  return text
    .split(/[\s,]+/)
    .map((t) => t.trim())
    .filter(Boolean)
    .map((t) => (t.startsWith("#") ? t : `#${t.replace(/^#+/, "")}`));
}

function formatBytes(bytes) {
  if (!bytes) return "";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function setUploadError(msg) {
  const errEl = document.getElementById("upload-error");
  if (!msg) {
    errEl.textContent = "";
    errEl.classList.add("d-none");
  } else {
    errEl.textContent = msg;
    errEl.classList.remove("d-none");
  }
}

function syncProductRequiredState() {
  const prodInput = document.getElementById("product_or_service");
  const prodLabel = document.getElementById("product-label");
  const hasImage = Boolean(selectedFile || activeMediaId);
  if (hasImage) {
    prodInput.required = false;
    prodLabel.textContent = "Product or service (optional with image)";
  } else {
    prodInput.required = true;
    prodLabel.textContent = "Product or service";
  }
}

function updateUploadPreviewUI({ previewSrc = null, filename = "", sizeText = "" } = {}) {
  const dropzone = document.getElementById("upload-dropzone");
  const box = document.getElementById("upload-preview-box");
  const img = document.getElementById("upload-preview-img");
  const meta = document.getElementById("upload-file-meta");

  if (!previewSrc) {
    dropzone.classList.remove("d-none");
    box.classList.add("d-none");
    img.removeAttribute("src");
    meta.textContent = "";
  } else {
    dropzone.classList.add("d-none");
    box.classList.remove("d-none");
    img.src = previewSrc;
    meta.textContent = sizeText ? `${filename} (${sizeText})` : filename;
  }
  syncProductRequiredState();
}

function clearSelectedImage({ alsoFromDraft = true } = {}) {
  selectedFile = null;
  activeMediaId = null;
  if (selectedLocalObjectUrl) {
    URL.revokeObjectURL(selectedLocalObjectUrl);
    selectedLocalObjectUrl = null;
  }
  const fileInput = document.getElementById("product-image-input");
  if (fileInput) fileInput.value = "";
  setUploadError("");
  updateUploadPreviewUI();

  if (alsoFromDraft && currentDraft) {
    delete currentDraft.media_id;
    delete currentDraft.image_path;
    delete currentDraft.image_filename;
    delete currentDraft.image_content_type;
    delete currentDraft.image_url;
    delete currentDraft.image_analysis;
    renderOutput();
  }
}

function handleChosenFile(file) {
  setUploadError("");
  if (!file) return;

  const validType = ALLOWED_MIME_TYPES.has(file.type) || ALLOWED_EXTENSIONS.test(file.name);
  if (!validType) {
    setUploadError("Unsupported file type. Please choose a JPG, JPEG, PNG, or WEBP image.");
    return;
  }
  if (file.size === 0) {
    setUploadError("The selected image file is empty.");
    return;
  }
  if (file.size > MAX_IMAGE_BYTES) {
    setUploadError("Image exceeds the 5 MB limit. Please choose a smaller image.");
    return;
  }

  if (selectedLocalObjectUrl) {
    URL.revokeObjectURL(selectedLocalObjectUrl);
  }
  selectedFile = file;
  activeMediaId = null;
  selectedLocalObjectUrl = URL.createObjectURL(file);

  updateUploadPreviewUI({
    previewSrc: selectedLocalObjectUrl,
    filename: file.name,
    sizeText: formatBytes(file.size),
  });
}

async function applyPreviewImage(imgEl, wrapEl, draft) {
  if (!draft) {
    wrapEl.classList.add("d-none");
    return;
  }

  // Prefer authenticated backend media URL, or local blob if just selected
  if (draft.image_url) {
    try {
      const url = await loadAuthenticatedMediaUrl(draft.image_url);
      if (url) {
        imgEl.src = url;
        imgEl.alt = draft.image_filename ? `Uploaded product photo: ${draft.image_filename}` : "Uploaded product photo";
        wrapEl.classList.remove("d-none");
        return;
      }
    } catch {
      // Fall back to local object URL if available
    }
  }

  if (selectedLocalObjectUrl) {
    imgEl.src = selectedLocalObjectUrl;
    imgEl.alt = selectedFile?.name || "Uploaded product photo";
    wrapEl.classList.remove("d-none");
    return;
  }

  imgEl.removeAttribute("src");
  wrapEl.classList.add("d-none");
}

function renderOutput() {
  const emptyEl = document.getElementById("output-empty");
  const loadingEl = document.getElementById("output-loading");
  const panelEl = document.getElementById("output-panel");
  const badgesEl = document.getElementById("output-badges");
  const noticeEl = document.getElementById("output-mode-notice");
  const deleteBtn = document.getElementById("btn-delete-content");
  const saveBtn = document.getElementById("btn-save-content");
  const removeOutImgBtn = document.getElementById("btn-remove-output-image");

  loadingEl?.classList.add("d-none");

  if (!currentDraft) {
    emptyEl.classList.remove("d-none");
    panelEl.classList.add("d-none");
    badgesEl.replaceChildren();
    return;
  }

  emptyEl.classList.add("d-none");
  panelEl.classList.remove("d-none");

  const isLiveGenerated = Boolean(currentDraft.model) && currentDraft.is_sample !== true && !savedContentId;
  const sourceBadge = isLiveGenerated
    ? el("span", {
        className: "mu-badge mu-badge-green",
        text: currentDraft.image_analysis
          ? `Groq Vision · ${currentDraft.model}`
          : `Groq AI · ${currentDraft.model}`,
      })
    : currentDraft.is_sample === true
      ? el("span", { className: "mu-badge mu-badge-orange", text: "Saved Sample Content" })
      : savedContentId
        ? el("span", { className: "mu-badge mu-badge-neutral", text: "Saved AI Content" })
        : null;

  const badges = [
    sourceBadge,
    currentDraft.platform
      ? el("span", { className: "mu-badge mu-badge-green", text: currentDraft.platform })
      : null,
    currentDraft.content_type
      ? el("span", { className: "mu-badge mu-badge-orange", text: currentDraft.content_type })
      : null,
  ].filter(Boolean);

  badgesEl.replaceChildren(...badges);

  if (currentDraft.notice) {
    noticeEl.className = currentDraft.is_sample
      ? "alert alert-info py-2 px-3 small mb-3"
      : "alert alert-success py-2 px-3 small mb-3";
    noticeEl.textContent = currentDraft.notice;
    noticeEl.classList.remove("d-none");
  } else {
    noticeEl.classList.add("d-none");
  }

  // Instagram-style preview header
  const bizName = activeSession?.business?.business_name || activeSession?.user?.full_name || "Your Business";
  document.getElementById("preview-brand-name").textContent = bizName;
  document.getElementById("preview-avatar").textContent = bizName.trim().charAt(0).toUpperCase() || "M";
  document.getElementById("preview-platform-meta").textContent = `${currentDraft.platform || "Instagram"} · ${currentDraft.content_type || "Post"} Preview`;

  // Original Uploaded Image preview
  const imgWrap = document.getElementById("out-image-wrap");
  const imgEl = document.getElementById("out-image-preview");
  applyPreviewImage(imgEl, imgWrap, currentDraft);

  const hasImage = Boolean(currentDraft.image_url || currentDraft.media_id);
  removeOutImgBtn.classList.toggle("d-none", !hasImage);

  // Image analysis callout
  const analysisBox = document.getElementById("out-image-analysis-box");
  const analysisText = document.getElementById("out-image-analysis");
  if (currentDraft.image_analysis) {
    analysisText.textContent = currentDraft.image_analysis;
    analysisBox.classList.remove("d-none");
  } else {
    analysisText.textContent = "";
    analysisBox.classList.add("d-none");
  }

  document.getElementById("out-title").textContent = currentDraft.title || "";
  document.getElementById("out-caption").textContent = currentDraft.caption || "";
  document.getElementById("out-cta").textContent = currentDraft.call_to_action || "";

  const tagsEl = document.getElementById("out-hashtags");
  tagsEl.replaceChildren(
    ...(currentDraft.hashtags || []).map((tag) =>
      el("span", { className: "mu-tag-chip", text: tag })
    )
  );

  deleteBtn.classList.toggle("d-none", !savedContentId);
  saveBtn.querySelector("span").textContent = savedContentId ? "Update Saved Content" : "Save Content";
}

function toggleEditMode(editing) {
  document.getElementById("output-read-view").classList.toggle("d-none", editing);
  document.getElementById("output-edit-form").classList.toggle("d-none", !editing);
  const imgNote = document.getElementById("edit-image-note");
  imgNote.classList.toggle("d-none", !editing || !(currentDraft?.image_url || currentDraft?.media_id));

  if (editing && currentDraft) {
    document.getElementById("edit-title").value = currentDraft.title || "";
    document.getElementById("edit-caption").value = currentDraft.caption || "";
    document.getElementById("edit-hashtags").value = (currentDraft.hashtags || []).join(" ");
    document.getElementById("edit-cta").value = currentDraft.call_to_action || "";
  }
}

async function runGeneration(triggerBtn, { isRegenerate = false } = {}) {
  const form = document.getElementById("content-generate-form");
  showAlert("studio-alert", "");
  setUploadError("");
  syncProductRequiredState();

  if (!form.checkValidity()) {
    form.reportValidity();
    form.querySelector(":invalid")?.focus();
    return;
  }

  generationAttempt = isRegenerate ? generationAttempt + 1 : 0;

  const platform = document.getElementById("platform").value;
  const contentType = document.getElementById("content_type").value;
  const product = document.getElementById("product_or_service").value.trim();
  const audience = document.getElementById("target_audience").value.trim();
  const objective = document.getElementById("objective").value.trim();
  const brandTone = document.getElementById("brand_tone").value;

  const useImageEndpoint = Boolean(selectedFile || activeMediaId);

  const genBtn = document.getElementById("generate-btn");
  const regenBtn = document.getElementById("btn-regenerate");
  const loadingEl = document.getElementById("output-loading");
  const loadingHeading = document.getElementById("loading-heading");
  const loadingSub = document.getElementById("loading-subtext");
  const emptyEl = document.getElementById("output-empty");
  const panelEl = document.getElementById("output-panel");
  const otherBtn = triggerBtn === genBtn ? regenBtn : genBtn;

  loadingHeading.textContent = useImageEndpoint
    ? "Analyzing your product photo..."
    : "Generating marketing content...";
  loadingSub.textContent = useImageEndpoint
    ? "Groq Vision is inspecting your image and crafting tailored social copy."
    : "Crafting tailored copy using your business profile.";

  if (otherBtn) otherBtn.disabled = true;
  emptyEl?.classList.add("d-none");
  panelEl?.classList.add("d-none");
  loadingEl?.classList.remove("d-none");

  try {
    await withButtonLoading(triggerBtn, "Generating...", async () => {
      let res;
      if (useImageEndpoint) {
        const fd = new FormData();
        fd.append("platform", platform);
        fd.append("content_type", contentType);
        fd.append("product_or_service", product);
        fd.append("target_audience", audience);
        fd.append("objective", objective);
        fd.append("brand_tone", brandTone);
        fd.append("regenerate", String(isRegenerate));
        fd.append("variation_seed", String(generationAttempt));
        if (selectedFile) {
          fd.append("image", selectedFile);
        } else if (activeMediaId) {
          fd.append("existing_media_id", activeMediaId);
        }
        res = await apiFetch("/api/content/generate-with-image", {
          method: "POST",
          body: fd,
        });
        // Keep uploaded media_id active for Generate Again without re-uploading bytes
        if (res.generated?.media_id) {
          activeMediaId = res.generated.media_id;
          selectedFile = null;
          if (res.generated.image_url) {
            const authedUrl = await loadAuthenticatedMediaUrl(res.generated.image_url);
            updateUploadPreviewUI({
              previewSrc: authedUrl,
              filename: res.generated.image_filename || "Uploaded image",
              sizeText: "",
            });
          }
        }
      } else {
        res = await apiFetch("/api/content/generate", {
          method: "POST",
          body: JSON.stringify({
            platform,
            content_type: contentType,
            product_or_service: product,
            target_audience: audience,
            objective,
            brand_tone: brandTone,
            regenerate: isRegenerate,
            variation_seed: generationAttempt,
          }),
        });
      }

      currentDraft = res.generated;
      savedContentId = null;
      toggleEditMode(false);
      renderOutput();
      showToast(`Generated fresh AI content via ${currentDraft.model || "Groq"}!`);
    });
  } catch (err) {
    loadingEl?.classList.add("d-none");
    if (currentDraft) {
      panelEl?.classList.remove("d-none");
    } else {
      emptyEl?.classList.remove("d-none");
    }
    showAlert("studio-alert", err.message);
  } finally {
    if (otherBtn) otherBtn.disabled = false;
  }
}

async function loadSavedContents() {
  const container = document.getElementById("saved-content-list");
  try {
    const res = await apiFetch("/api/content");
    const items = res.contents || [];
    container.replaceChildren();

    if (items.length === 0) {
      container.appendChild(
        el("div", { className: "col-12" }, [
          el("div", { className: "mu-empty-state py-4" }, [
            el("p", { className: "small text-secondary mb-0", text: "No saved content yet. Generate a post above and click Save Content." }),
          ]),
        ])
      );
      return;
    }

    items.slice(0, 6).forEach((item) => {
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
        el("div", { className: "border rounded-4 p-3 h-100 d-flex flex-column bg-white" }, [
          thumbImg
            ? el("div", { className: "mu-content-thumb-wrap" }, [thumbImg])
            : null,
          el("div", { className: "d-flex flex-wrap justify-content-between align-items-center gap-2 mb-2" }, [
            el("span", { className: "mu-badge mu-badge-green", text: item.platform }),
            el("span", {
              className: item.is_sample ? "mu-badge mu-badge-neutral" : "mu-badge mu-badge-orange",
              text: item.is_sample ? "Saved Sample Content" : item.content_type,
            }),
          ]),
          el("h3", { className: "h6 mb-1", text: item.title }),
          el("p", {
            className: "small text-secondary mb-3 flex-grow-1",
            text:
              item.caption.length > 130
                ? `${item.caption.slice(0, 130)}...`
                : item.caption,
          }),
          el("div", { className: "d-flex gap-2" }, [
            el("button", {
              type: "button",
              className: "btn btn-soft btn-sm flex-grow-1",
              text: "Load in Editor",
              onClick: async () => {
                currentDraft = {
                  ...item,
                  notice: item.is_sample
                    ? "Loaded pre-saved sample content from MongoDB (not newly generated by Groq)."
                    : "Loaded saved AI content from MongoDB.",
                };
                savedContentId = item.id;
                if (item.media_id && item.image_url) {
                  activeMediaId = item.media_id;
                  selectedFile = null;
                  try {
                    const authedUrl = await loadAuthenticatedMediaUrl(item.image_url);
                    updateUploadPreviewUI({
                      previewSrc: authedUrl,
                      filename: item.image_filename || item.media_id,
                    });
                  } catch {
                    updateUploadPreviewUI();
                  }
                } else {
                  clearSelectedImage({ alsoFromDraft: false });
                }
                toggleEditMode(false);
                renderOutput();
                window.scrollTo({ top: 0, behavior: "smooth" });
              },
            }),
            el("button", {
              type: "button",
              className: "btn btn-outline-danger btn-sm",
              "aria-label": `Delete ${item.title}`,
              onClick: async () => {
                const ok = await confirmDialog({
                  title: "Delete saved content?",
                  message: `Are you sure you want to delete "${item.title}"? This cannot be undone.`,
                });
                if (!ok) return;
                try {
                  await apiFetch(`/api/content/${item.id}`, { method: "DELETE" });
                  if (savedContentId === item.id) {
                    currentDraft = null;
                    savedContentId = null;
                    renderOutput();
                  }
                  showToast("Content deleted.");
                  loadSavedContents();
                } catch (err) {
                  showToast(err.message, "error");
                }
              },
            }, [el("i", { className: "bi bi-trash", "aria-hidden": "true" })]),
          ]),
        ]),
      ]);
      container.appendChild(card);
    });
  } catch (err) {
    container.replaceChildren(
      el("div", { className: "col-12 text-danger small", text: err.message })
    );
  }
}

function wireUploadControls() {
  const fileInput = document.getElementById("product-image-input");
  const dropzone = document.getElementById("upload-dropzone");
  const chooseBtn = document.getElementById("choose-image-btn");
  const replaceBtn = document.getElementById("replace-upload-btn");
  const removeBtn = document.getElementById("remove-upload-btn");

  const openPicker = () => fileInput.click();

  chooseBtn.addEventListener("click", (e) => {
    e.stopPropagation();
    openPicker();
  });
  replaceBtn.addEventListener("click", openPicker);
  document.getElementById("btn-replace-output-image").addEventListener("click", openPicker);

  dropzone.addEventListener("click", openPicker);
  dropzone.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      openPicker();
    }
  });

  ["dragenter", "dragover"].forEach((evt) => {
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.add("is-dragover");
    });
  });

  ["dragleave", "drop"].forEach((evt) => {
    dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      dropzone.classList.remove("is-dragover");
    });
  });

  dropzone.addEventListener("drop", (e) => {
    const file = e.dataTransfer?.files?.[0];
    if (file) handleChosenFile(file);
  });

  fileInput.addEventListener("change", () => {
    const file = fileInput.files?.[0];
    if (file) {
      handleChosenFile(file);
      // If output is currently open, sync local preview in the social card until next generate
      if (currentDraft && selectedLocalObjectUrl) {
        currentDraft = {
          ...currentDraft,
          image_url: selectedLocalObjectUrl,
          image_filename: file.name,
        };
        delete currentDraft.media_id;
        renderOutput();
      }
    }
  });

  removeBtn.addEventListener("click", () => {
    clearSelectedImage({ alsoFromDraft: true });
    showToast("Product image removed.");
  });

  document.getElementById("btn-remove-output-image").addEventListener("click", () => {
    clearSelectedImage({ alsoFromDraft: true });
    showToast("Image removed from preview.");
  });
}

async function init() {
  const session = await requireAuth();
  if (!session) return;
  activeSession = session;

  renderAppShell({
    activePage: "content-studio",
    pageTitle: "AI Content Studio",
    session,
  });

  const biz = session.business;
  const noteEl = document.getElementById("business-context-note");
  if (biz) {
    noteEl.textContent = `Using profile: ${biz.business_name} (${biz.category})`;
    document.getElementById("target_audience").value = biz.target_audience || "";
    const firstProd = (biz.products_services || "").split(",")[0]?.trim();
    if (firstProd) {
      document.getElementById("product_or_service").value = firstProd;
    }
  } else {
    noteEl.textContent = "No Business Profile saved yet.";
    showAlert(
      "studio-alert",
      "Set up your Business Profile first so AI can tailor copy to your brand.",
      "warning"
    );
  }

  wireUploadControls();

  const genForm = document.getElementById("content-generate-form");
  initFormValidation(genForm);
  genForm.addEventListener("submit", async (e) => {
    e.preventDefault();
    await runGeneration(document.getElementById("generate-btn"), { isRegenerate: false });
  });

  document.getElementById("btn-regenerate").addEventListener("click", async (e) => {
    await runGeneration(e.currentTarget, { isRegenerate: true });
  });

  document.getElementById("btn-edit-content").addEventListener("click", () => {
    toggleEditMode(true);
  });

  document.getElementById("cancel-edit-btn").addEventListener("click", () => {
    toggleEditMode(false);
  });

  document.getElementById("output-edit-form").addEventListener("submit", (e) => {
    e.preventDefault();
    if (!currentDraft) return;
    currentDraft = {
      ...currentDraft,
      title: document.getElementById("edit-title").value.trim(),
      caption: document.getElementById("edit-caption").value.trim(),
      hashtags: parseHashtagsInput(document.getElementById("edit-hashtags").value),
      call_to_action: document.getElementById("edit-cta").value.trim(),
    };
    toggleEditMode(false);
    renderOutput();
    showToast("Edits applied. Click Save Content to store them.");
  });

  document.getElementById("btn-copy-caption").addEventListener("click", async () => {
    if (!currentDraft) return;
    const text = [
      currentDraft.title,
      "",
      currentDraft.caption,
      "",
      currentDraft.call_to_action,
    ].join("\n");
    try {
      await navigator.clipboard.writeText(text);
      showToast("Caption copied to clipboard!");
    } catch {
      showToast("Unable to access clipboard. Please copy manually.", "warning");
    }
  });

  document.getElementById("btn-copy-hashtags").addEventListener("click", async () => {
    if (!currentDraft) return;
    const tags = (currentDraft.hashtags || []).join(" ");
    if (!tags) {
      showToast("No hashtags to copy.", "warning");
      return;
    }
    try {
      await navigator.clipboard.writeText(tags);
      showToast("Hashtags copied to clipboard!");
    } catch {
      showToast("Unable to access clipboard. Please copy manually.", "warning");
    }
  });

  document.getElementById("btn-save-content").addEventListener("click", async (e) => {
    if (!currentDraft) return;
    const btn = e.currentTarget;
    const payload = {
      title: currentDraft.title,
      platform: currentDraft.platform,
      content_type: currentDraft.content_type,
      caption: currentDraft.caption,
      hashtags: currentDraft.hashtags || [],
      call_to_action: currentDraft.call_to_action,
      media_id: currentDraft.media_id || null,
      image_path: currentDraft.image_path || null,
      image_filename: currentDraft.image_filename || null,
      image_content_type: currentDraft.image_content_type || null,
      image_analysis: currentDraft.image_analysis || null,
      is_sample: false,
    };

    try {
      await withButtonLoading(btn, "Saving...", async () => {
        if (savedContentId) {
          const res = await apiFetch(`/api/content/${savedContentId}`, {
            method: "PUT",
            body: JSON.stringify(payload),
          });
          currentDraft = { ...currentDraft, ...res.content };
          showToast("Saved content updated!");
        } else {
          const res = await apiFetch("/api/content", {
            method: "POST",
            body: JSON.stringify(payload),
          });
          savedContentId = res.content.id;
          currentDraft = { ...currentDraft, ...res.content };
          showToast("Content and image saved to MongoDB!");
        }
        renderOutput();
        await loadSavedContents();
      });
    } catch (err) {
      showAlert("studio-alert", err.message);
    }
  });

  document.getElementById("btn-delete-content").addEventListener("click", async () => {
    if (!savedContentId) return;
    const ok = await confirmDialog({
      title: "Delete saved content?",
      message: `Delete "${currentDraft?.title}" from your saved library?`,
    });
    if (!ok) return;
    try {
      await apiFetch(`/api/content/${savedContentId}`, { method: "DELETE" });
      currentDraft = null;
      savedContentId = null;
      clearSelectedImage({ alsoFromDraft: false });
      renderOutput();
      showToast("Content deleted.");
      await loadSavedContents();
    } catch (err) {
      showAlert("studio-alert", err.message);
    }
  });

  await loadSavedContents();
}

init();
