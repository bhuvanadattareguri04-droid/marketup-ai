import { getToken } from "./api.js";

if (getToken()) {
  const heroPrimary = document.querySelector(".mu-hero a[href='register.html']");
  if (heroPrimary) {
    heroPrimary.href = "dashboard.html";
    const span = heroPrimary.querySelector("span");
    if (span) span.textContent = "Go to Dashboard";
  }
}
