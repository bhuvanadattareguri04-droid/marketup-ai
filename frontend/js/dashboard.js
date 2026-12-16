import { apiFetch, requireAuth } from "./api.js";
import { el, formatPlainDate, renderAppShell, showAlert } from "./ui.js";

const chartInstances = [];

function destroyCharts() {
  while (chartInstances.length) {
    chartInstances.pop().destroy();
  }
}

function renderEmptyList(container, message, ctaHref, ctaLabel) {
  container.replaceChildren(
    el("div", { className: "mu-empty-state py-3 px-2" }, [
      el("p", { className: "small text-secondary mb-2", text: message }),
      ctaHref
        ? el("a", { href: ctaHref, className: "btn btn-soft btn-sm", text: ctaLabel })
        : null,
    ])
  );
}

function renderCharts(activity) {
  destroyCharts();
  if (typeof Chart === "undefined") return;

  const green = "#26483D";
  const orange = "#D98C55";
  const peach = "#E6A477";
  const muted = "#6F7D75";
  const secondaryBg = "#E9E9DF";

  // 1. Content by Type
  const typeCounts = activity.content_by_type?.counts || [];
  const hasContentData = typeCounts.some((n) => n > 0);
  document.getElementById("chart-type-empty").classList.toggle("d-none", hasContentData);
  document.getElementById("chart-type-wrap").classList.toggle("d-none", !hasContentData);

  if (hasContentData) {
    chartInstances.push(
      new Chart(document.getElementById("chart-content-type"), {
        type: "bar",
        data: {
          labels: activity.content_by_type.labels,
          datasets: [
            {
              label: "Saved items",
              data: typeCounts,
              backgroundColor: [green, orange, peach, "#4f7266"],
              borderRadius: 8,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { display: false } },
          scales: {
            y: { beginAtZero: true, ticks: { precision: 0 } },
            x: { grid: { display: false } },
          },
        },
      })
    );
  }

  // 2. Planned vs Completed vs Draft
  const statusCounts = activity.planner_by_status?.counts || [];
  const hasStatusData = statusCounts.some((n) => n > 0);
  document.getElementById("chart-status-empty").classList.toggle("d-none", hasStatusData);
  document.getElementById("chart-status-wrap").classList.toggle("d-none", !hasStatusData);

  if (hasStatusData) {
    chartInstances.push(
      new Chart(document.getElementById("chart-post-status"), {
        type: "doughnut",
        data: {
          labels: activity.planner_by_status.labels,
          datasets: [
            {
              data: statusCounts,
              backgroundColor: [orange, green, secondaryBg],
              borderWidth: 2,
              borderColor: "#FFFFFF",
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          cutout: "62%",
          plugins: {
            legend: { position: "bottom" },
          },
        },
      })
    );
  }

  // 3. 7-Day Activity Overview
  const ov = activity.activity_overview || { labels: [], contents: [], planned_posts: [], campaigns: [] };
  const hasActivity =
    ov.contents.some((n) => n > 0) ||
    ov.planned_posts.some((n) => n > 0) ||
    ov.campaigns.some((n) => n > 0);
  document.getElementById("chart-activity-empty").classList.toggle("d-none", hasActivity);
  document.getElementById("chart-activity-wrap").classList.toggle("d-none", !hasActivity);

  if (hasActivity) {
    chartInstances.push(
      new Chart(document.getElementById("chart-activity-overview"), {
        type: "line",
        data: {
          labels: ov.labels,
          datasets: [
            {
              label: "Content",
              data: ov.contents,
              borderColor: green,
              backgroundColor: "rgba(38, 72, 61, 0.12)",
              tension: 0.3,
              fill: true,
            },
            {
              label: "Scheduled",
              data: ov.planned_posts,
              borderColor: orange,
              backgroundColor: "rgba(217, 140, 85, 0.14)",
              tension: 0.3,
              fill: false,
            },
            {
              label: "Campaigns",
              data: ov.campaigns,
              borderColor: muted,
              tension: 0.3,
              fill: false,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          plugins: { legend: { position: "bottom" } },
          scales: {
            y: { beginAtZero: true, ticks: { precision: 0 } },
            x: { grid: { display: false } },
          },
        },
      })
    );
  }
}

async function init() {
  const session = await requireAuth();
  if (!session) return;

  renderAppShell({
    activePage: "dashboard",
    pageTitle: "Marketing Dashboard",
    session,
  });

  const firstName = (session.user?.full_name || "there").split(" ")[0];
  document.getElementById("dash-greeting").textContent = `Welcome back, ${firstName}`;
  document.getElementById("dash-subtitle").textContent = session.business
    ? `${session.business.business_name} · ${session.business.category} (${session.business.location})`
    : "Complete your Business Profile to unlock personalized AI content and campaigns.";

  if (!session.has_business_profile) {
    showAlert(
      "dash-alert",
      "You haven't set up your Business Profile yet. Add your business details so AI tools tailor every output.",
      "warning"
    );
  }

  try {
    const [stats, activity] = await Promise.all([
      apiFetch("/api/dashboard/stats"),
      apiFetch("/api/dashboard/activity"),
    ]);

    const totals = stats.totals || {};
    document.getElementById("stat-campaigns").textContent = String(totals.saved_campaigns ?? 0);
    document.getElementById("stat-active-campaigns").textContent = String(totals.active_campaigns ?? 0);
    document.getElementById("stat-planned").textContent = String(totals.total_planner_posts ?? 0);
    document.getElementById("stat-planned-sub").textContent = `${totals.planned_posts ?? 0} planned · ${totals.completed_posts ?? 0} completed`;
    document.getElementById("stat-content").textContent = String(totals.generated_content ?? 0);

    // Recent content
    const contentList = document.getElementById("recent-content-list");
    const recContent = stats.recent_content || [];
    if (recContent.length === 0) {
      renderEmptyList(contentList, "No saved content yet.", "content-studio.html", "Generate Content");
    } else {
      contentList.replaceChildren(
        ...recContent.map((item) =>
          el("div", { className: "border rounded-3 p-2 px-3 bg-white" }, [
            el("div", { className: "d-flex justify-content-between align-items-center mb-1" }, [
              el("span", { className: "mu-badge mu-badge-green", text: item.platform }),
              el("span", { className: "small text-muted", text: item.content_type }),
            ]),
            el("div", { className: "fw-semibold small text-truncate", text: item.title }),
          ])
        )
      );
    }

    // Recent campaigns
    const campList = document.getElementById("recent-campaigns-list");
    const recCamps = stats.recent_campaigns || [];
    if (recCamps.length === 0) {
      renderEmptyList(campList, "No saved campaigns yet.", "campaign-studio.html", "Create Campaign");
    } else {
      campList.replaceChildren(
        ...recCamps.map((c) =>
          el("div", { className: "border rounded-3 p-2 px-3 bg-white" }, [
            el("div", { className: "d-flex justify-content-between align-items-center mb-1" }, [
              el("span", { className: "mu-badge mu-badge-orange", text: c.status || "Draft" }),
              el("span", { className: "small text-muted", text: `₹${Number(c.budget || 0).toLocaleString()} · ${c.duration}` }),
            ]),
            el("div", { className: "fw-semibold small text-truncate", text: c.campaign_name }),
            el("div", { className: "small text-secondary text-truncate", text: c.objective }),
          ])
        )
      );
    }

    // Recent activity feed
    const feedList = document.getElementById("recent-activity-list");
    const feed = activity.recent_activity || [];
    if (feed.length === 0) {
      renderEmptyList(feedList, "No marketing activity recorded yet.", "content-planner.html", "Plan Your Week");
    } else {
      feedList.replaceChildren(
        ...feed.map((act) =>
          el("div", { className: "border rounded-3 p-2 px-3 bg-white d-flex justify-content-between align-items-start gap-2" }, [
            el("div", { className: "min-width-0" }, [
              el("div", { className: "fw-semibold small text-truncate", text: act.title }),
              el("div", { className: "small text-muted", text: act.subtitle }),
            ]),
            el("span", {
              className: "small text-muted flex-shrink-0",
              text: formatPlainDate(act.timestamp),
            }),
          ])
        )
      );
    }

    renderCharts(activity);
  } catch (err) {
    showAlert("dash-alert", err.message);
  }
}

init();
