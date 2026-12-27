/**
 * Jobmart Nepal Design System & API State Controller:
 * - Light/dark theme state (localStorage)
 * - Active navigation highlighting & mobile navigation drawer
 * - Accessible Modal, Drawer, Dropdown & Tabs controllers
 * - Inline form field validation & password visibility toggle (Stories 1, 3, 4, 6)
 * - CV upload pre-flight validation (Story 13)
 * - Async API calls with X-CSRF-Token & instant DOM state updates
 */

(function () {
  "use strict";

  const root = document.documentElement;
  const THEME_KEY = "jobmart_theme";
  const csrfMeta = document.querySelector('meta[name="csrf-token"]');
  const csrfToken = csrfMeta ? csrfMeta.getAttribute("content") : "";

  document.querySelectorAll("[data-report-url]").forEach(function (row) {
    row.style.cursor = "pointer";

    function openReport() {
      window.location.href = row.getAttribute("data-report-url");
    }

    row.addEventListener("click", function (event) {
      if (event.target.closest("a, button, input, select, textarea")) return;
      openReport();
    });
    row.addEventListener("keydown", function (event) {
      if (event.key === "Enter") openReport();
    });
  });

  function applyTheme(theme) {
    const chosen = theme === "dark" ? "dark" : "light";
    root.setAttribute("data-theme", chosen);
    try {
      localStorage.setItem(THEME_KEY, chosen);
    } catch (_err) {}
    const btn = document.getElementById("theme-toggle");
    if (btn) {
      btn.setAttribute("aria-pressed", chosen === "dark" ? "true" : "false");
      btn.textContent = chosen === "dark" ? "Light mode" : "Dark mode";
    }
  }

  let savedTheme = "light";
  try {
    savedTheme = localStorage.getItem(THEME_KEY) || "light";
  } catch (_err) {}
  applyTheme(savedTheme);

  const themeBtn = document.getElementById("theme-toggle");
  if (themeBtn) {
    themeBtn.addEventListener("click", function () {
      const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      applyTheme(next);
    });
  }

  function showToast(kind, message) {
    const stack = document.getElementById("live-toast-stack");
    if (!stack || !message) return;
    const cls =
      kind === "success"
        ? "toast-success"
        : kind === "warning"
        ? "toast-warning"
        : "toast-error";
    const el = document.createElement("div");
    el.className = "toast " + cls;
    const span = document.createElement("span");
    span.textContent = message;
    const closeBtn = document.createElement("button");
    closeBtn.type = "button";
    closeBtn.className = "btn btn-ghost btn-sm";
    closeBtn.textContent = "Dismiss";
    closeBtn.setAttribute("aria-label", "Dismiss message");
    closeBtn.addEventListener("click", function () {
      el.remove();
    });
    el.appendChild(span);
    el.appendChild(closeBtn);
    stack.appendChild(el);
  }

  async function apiJson(url, method, bodyObj) {
    const headers = {
      "X-CSRF-Token": csrfToken,
      Accept: "application/json",
    };
    const opts = { method: method || "GET", headers };
    if (bodyObj !== undefined) {
      headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(bodyObj);
    }
    const res = await fetch(url, opts);
    const data = await res.json().catch(function () {
      return {};
    });
    return { ok: res.ok, status: res.status, data };
  }

  // Story 5: Active navigation highlight & mobile drawer toggle
  const menuBtn = document.getElementById("mobile-menu-toggle");
  const navLinks = document.getElementById("primary-nav");
  if (navLinks) {
    const currentPath = window.location.pathname;
    navLinks.querySelectorAll("a.nav-link").forEach(function (link) {
      const href = link.getAttribute("href");
      if (href && href !== "/" && currentPath.startsWith(href)) {
        link.classList.add("is-active");
      }
    });
  }
  if (menuBtn && navLinks) {
    menuBtn.addEventListener("click", function () {
      const isOpen = navLinks.classList.toggle("is-open");
      menuBtn.setAttribute("aria-expanded", isOpen ? "true" : "false");
    });
  }

  // Reusable Dropdown menus
  document.querySelectorAll("[data-dropdown-toggle]").forEach(function (btn) {
    btn.addEventListener("click", function (e) {
      e.stopPropagation();
      const id = btn.getAttribute("data-dropdown-toggle");
      const menu = document.getElementById(id);
      if (!menu) return;
      const open = menu.hasAttribute("hidden");
      document.querySelectorAll(".dropdown-menu").forEach(function (m) {
        m.setAttribute("hidden", "");
      });
      if (open) menu.removeAttribute("hidden");
      btn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  });
  document.addEventListener("click", function () {
    document.querySelectorAll(".dropdown-menu").forEach(function (m) {
      m.setAttribute("hidden", "");
    });
  });

  // Reusable Drawer controller
  document.querySelectorAll("[data-drawer-open]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const drawer = document.getElementById(btn.getAttribute("data-drawer-open"));
      if (!drawer) return;
      drawer.removeAttribute("hidden");
      const firstFocus = drawer.querySelector("button, a, input, select");
      if (firstFocus) firstFocus.focus();
    });
  });
  document.querySelectorAll("[data-drawer-close]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const drawer = btn.closest(".drawer-backdrop");
      if (drawer) drawer.setAttribute("hidden", "");
    });
  });

  // Reusable Tabs controller
  document.querySelectorAll("[data-tab-group]").forEach(function (group) {
    const tabs = group.querySelectorAll("[data-tab-target]");
    tabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        const target = tab.getAttribute("data-tab-target");
        tabs.forEach(function (t) {
          const active = t === tab;
          t.setAttribute("aria-selected", active ? "true" : "false");
          t.classList.toggle("is-active", active);
          const panel = document.getElementById(t.getAttribute("data-tab-target"));
          if (panel) {
            if (active) panel.removeAttribute("hidden");
            else panel.setAttribute("hidden", "");
          }
        });
      });
    });
  });

  // Dismiss existing server-flashed toasts
  document.querySelectorAll("[data-dismiss-toast]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const toast = btn.closest(".toast");
      if (toast) toast.remove();
    });
  });

  // Stories 1, 3, 4, 6: Password visibility toggle & inline field validation
  document.querySelectorAll('input[type="password"]').forEach(function (input) {
    if (input.parentElement && !input.parentElement.classList.contains("input-row")) {
      const wrapper = document.createElement("div");
      wrapper.className = "input-row";
      input.parentNode.insertBefore(wrapper, input);
      wrapper.appendChild(input);
      input.style.paddingRight = "4.2rem";

      const toggle = document.createElement("button");
      toggle.type = "button";
      toggle.className = "btn btn-ghost btn-sm password-toggle-btn";
      toggle.textContent = "Show";
      toggle.setAttribute("aria-label", "Toggle password visibility");
      toggle.addEventListener("click", function () {
        const show = input.type === "password";
        input.type = show ? "text" : "password";
        toggle.textContent = show ? "Hide" : "Show";
      });
      wrapper.appendChild(toggle);
    }
  });

  document.querySelectorAll("form").forEach(function (form) {
    form.querySelectorAll("input[required], select[required], textarea[required]").forEach(function (el) {
      el.addEventListener("blur", function () {
        const group = el.closest(".form-group");
        if (!group) return;
        let err = group.querySelector(".field-error");
        if (!el.checkValidity()) {
          el.classList.add("is-invalid");
          if (!err) {
            err = document.createElement("div");
            err.className = "field-error";
            group.appendChild(err);
          }
          err.textContent = el.validationMessage || "Enter a valid value.";
        } else {
          el.classList.remove("is-invalid");
          if (err) err.remove();
        }
      });
    });
  });

  // Story 13: Client-side CV file type & size check
  const cvInput = document.getElementById("cv_file");
  if (cvInput) {
    cvInput.addEventListener("change", function () {
      const file = cvInput.files && cvInput.files[0];
      if (!file) return;
      const ext = file.name.split(".").pop().toLowerCase();
      if (["pdf", "docx"].indexOf(ext) === -1) {
        showToast("error", "Unsupported file format. Upload a PDF or DOCX file.");
        cvInput.value = "";
        return;
      }
      if (file.size > 2 * 1024 * 1024) {
        showToast("error", "File exceeds the 2 MB limit. Choose a smaller CV file.");
        cvInput.value = "";
        return;
      }
      showToast("success", "Selected CV: " + file.name);
    });
  }

  // Story 7: Async Seeker Profile save
  const profileForm = document.querySelector("form[data-api-profile-form]");
  if (profileForm) {
    profileForm.addEventListener("submit", async function (event) {
      event.preventDefault();
      const submitBtn = profileForm.querySelector('button[type="submit"]');
      const origText = submitBtn ? submitBtn.textContent : "";
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = "Saving changes...";
      }
      const fd = new FormData(profileForm);
      const payload = {
        headline: fd.get("headline") || "",
        education: fd.get("education") || "Bachelors",
        experience_years: Number(fd.get("experience_years") || 0),
        location: fd.get("location") || "Kathmandu",
        min_salary_npr: Number(fd.get("min_salary_npr") || 0),
        job_types: fd.getAll("job_types"),
        remote_preferred: Boolean(fd.get("remote_preferred")),
      };
      try {
        const resp = await apiJson("/api/seeker/profile", "POST", payload);
        showToast(resp.ok ? "success" : "error", resp.data.message || "Profile changes saved.");
      } catch (_err) {
        profileForm.submit();
      } finally {
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.classList.remove("is-loading");
          submitBtn.textContent = origText;
        }
      }
    });
  }

  // Story 8: Render skill chips helper + async Add / Remove skill
  function renderSkillChips(skills) {
    const container = document.getElementById("skill-chips-container");
    if (!container) return;
    container.innerHTML = "";
    if (!skills || !skills.length) {
      const empty = document.createElement("div");
      empty.id = "skills-empty-state";
      empty.className = "empty-state";
      empty.style.width = "100%";
      empty.textContent = "No skills added yet. Add skills to build your profile.";
      container.appendChild(empty);
      return;
    }
    skills.forEach(function (s) {
      const chip = document.createElement("div");
      chip.className = "skill-chip";
      chip.setAttribute("data-skill-id", s.id);
      const textWrap = document.createElement("span");
      const strong = document.createElement("strong");
      strong.textContent = s.name;
      const lvl = document.createElement("span");
      lvl.style.cssText = "font-size:0.78rem; color:var(--text-muted); margin-left:0.25rem;";
      lvl.textContent = "(" + s.level + ")";
      textWrap.appendChild(strong);
      textWrap.appendChild(lvl);

      const delBtn = document.createElement("button");
      delBtn.type = "button";
      delBtn.className = "btn btn-ghost btn-sm";
      delBtn.style.cssText = "padding:0 0.35rem; min-height:24px;";
      delBtn.textContent = "\u00d7";
      delBtn.setAttribute("data-api-skill-delete", s.id);
      delBtn.setAttribute("aria-label", "Remove " + s.name);
      delBtn.addEventListener("click", handleSkillDeleteClick);

      chip.appendChild(textWrap);
      chip.appendChild(delBtn);
      container.appendChild(chip);
    });
  }

  async function handleSkillDeleteClick(event) {
    event.preventDefault();
    const btn = event.currentTarget;
    const skillId = btn.getAttribute("data-api-skill-delete");
    btn.disabled = true;
    try {
      const resp = await apiJson("/api/seeker/skills/" + encodeURIComponent(skillId), "DELETE");
      if (resp.ok) {
        renderSkillChips(resp.data.skills || []);
        showToast("success", resp.data.message || "Skill removed.");
      } else {
        showToast("error", resp.data.message || "Failed to remove skill. Retry.");
      }
    } catch (_err) {
      const form = btn.closest("form");
      if (form) form.submit();
    }
  }

  document.querySelectorAll("[data-api-skill-delete]").forEach(function (btn) {
    btn.addEventListener("click", handleSkillDeleteClick);
  });

  const skillForm = document.querySelector("form[data-api-skill-form]");
  if (skillForm) {
    skillForm.addEventListener("submit", async function (event) {
      event.preventDefault();
      const input = skillForm.querySelector('input[name="skill_name"]');
      const select = skillForm.querySelector('select[name="level"]');
      const submitBtn = skillForm.querySelector('button[type="submit"]');
      const origText = submitBtn ? submitBtn.textContent : "";
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = "Adding skill...";
      }
      try {
        const resp = await apiJson("/api/seeker/skills", "POST", {
          skill_name: input ? input.value : "",
          level: select ? select.value : "Intermediate",
        });
        if (resp.ok) {
          renderSkillChips(resp.data.skills || []);
          if (input) input.value = "";
          showToast("success", resp.data.message || "Skill added.");
        } else {
          showToast("error", resp.data.message || "Enter a non-duplicate skill name.");
        }
      } catch (_err) {
        skillForm.submit();
      } finally {
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.classList.remove("is-loading");
          submitBtn.textContent = origText;
        }
      }
    });
  }

  // Story 14: Async job application submit
  const applyForm = document.querySelector("form[data-api-apply-form]");
  if (applyForm) {
    applyForm.addEventListener("submit", async function (event) {
      event.preventDefault();
      const jobId = applyForm.getAttribute("data-api-apply-form");
      const btn = applyForm.querySelector('button[type="submit"]');
      const note = applyForm.querySelector('textarea[name="cover_note"]')?.value || "";
      if (btn) {
        btn.disabled = true;
        btn.textContent = "Submitting application...";
      }
      try {
        const resp = await apiJson("/api/jobs/" + encodeURIComponent(jobId) + "/apply", "POST", {
          cover_note: note,
        });
        if (resp.ok) {
          const wrapper = document.getElementById("apply-section-" + jobId);
          if (wrapper) {
            wrapper.innerHTML =
              '<div class="state-banner state-banner--success" style="margin-top:16px;"><span>Application submitted. Current status: <strong>Applied</strong></span><a href="/seeker/applications" class="btn btn-secondary btn-sm">View timeline</a></div>';
          }
          showToast("success", resp.data.message || "Application submitted.");
        } else {
          showToast("error", resp.data.message || "Application could not be saved. Check your profile and retry.");
          if (btn) {
            btn.disabled = false;
            btn.textContent = "Submit application";
          }
        }
      } catch (_err) {
        applyForm.submit();
      }
    });
  }

  // Story 11: Async Employer job status Close/Reopen toggle
  document.querySelectorAll("form[data-api-job-status]").forEach(function (form) {
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      const jobId = form.getAttribute("data-api-job-status");
      const statusInput = form.querySelector('input[name="status"]');
      const nextStatus = statusInput ? statusInput.value : "closed";
      const btn = form.querySelector('button[type="submit"]');
      if (btn) btn.disabled = true;
      const resp = await apiJson("/api/employer/jobs/" + encodeURIComponent(jobId) + "/status", "PATCH", {
        status: nextStatus,
      });
      if (btn) btn.disabled = false;
      if (resp.ok) {
        const row = form.closest("tr");
        const badge = row ? row.querySelector(".job-status-badge") : null;
        if (badge) {
          badge.textContent = nextStatus.charAt(0).toUpperCase() + nextStatus.slice(1);
          badge.className =
            "badge job-status-badge " + (nextStatus === "open" ? "badge-success" : "badge-neutral");
        }
        if (statusInput) statusInput.value = nextStatus === "open" ? "closed" : "open";
        if (btn) btn.textContent = nextStatus === "open" ? "Close" : "Reopen";
        showToast("success", resp.data.message || "Job status updated.");
      } else {
        showToast("error", resp.data.message || "Status update failed. Retry.");
      }
    });
  });

  // Story 16: Async Employer applicant status update
  document.querySelectorAll("form[data-api-app-status]").forEach(function (form) {
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      const appId = form.getAttribute("data-api-app-status");
      const select = form.querySelector('select[name="status"]');
      const nextStatus = select ? select.value : "";
      const btn = form.querySelector('button[type="submit"]');
      if (btn) btn.disabled = true;
      const resp = await apiJson("/api/employer/applications/" + encodeURIComponent(appId) + "/status", "POST", {
        status: nextStatus,
      });
      if (btn) btn.disabled = false;
      if (resp.ok) {
        const card = form.closest("article");
        const badge = card ? card.querySelector(".app-status-badge") : null;
        if (badge) badge.textContent = "Current: " + nextStatus;
        showToast("success", resp.data.message || "Application status updated.");
      } else {
        showToast("error", resp.data.message || "Could not update status. Retry.");
      }
    });
  });

  // Story 9: Async Employer Company Profile save
  const companyForm = document.querySelector("form[data-api-company-form]");
  if (companyForm) {
    companyForm.addEventListener("submit", async function (event) {
      event.preventDefault();
      const submitBtn = companyForm.querySelector('button[type="submit"]');
      const origText = submitBtn ? submitBtn.textContent : "";
      if (submitBtn) {
        submitBtn.disabled = true;
        submitBtn.textContent = "Saving changes...";
      }
      const fd = new FormData(companyForm);
      const payload = {
        name: fd.get("name") || "",
        location: fd.get("location") || "Kathmandu",
        website: fd.get("website") || "",
        description: fd.get("description") || "",
      };
      try {
        const resp = await apiJson("/api/employer/company", "POST", payload);
        showToast(resp.ok ? "success" : "error", resp.data.message || "Company profile saved.");
      } catch (_err) {
        companyForm.submit();
      } finally {
        if (submitBtn) {
          submitBtn.disabled = false;
          submitBtn.classList.remove("is-loading");
          submitBtn.textContent = origText;
        }
      }
    });
  }



  // Submit loading state on non-API forms marked data-loading-form
  document.querySelectorAll("form[data-loading-form]").forEach(function (form) {
    if (
      form.hasAttribute("data-api-profile-form") ||
      form.hasAttribute("data-api-company-form") ||
      form.hasAttribute("data-api-skill-form") ||
      form.hasAttribute("data-api-apply-form")
    ) {
      return;
    }
    form.addEventListener("submit", function () {
      const submitBtn = form.querySelector('button[type="submit"]');
      if (submitBtn) {
        submitBtn.classList.add("is-loading");
        submitBtn.disabled = true;
        const loadingText = submitBtn.getAttribute("data-loading-text");
        if (loadingText) {
          submitBtn.textContent = loadingText;
        }
      }
    });
  });

  // Accessible confirmation modal for destructive actions (Escape + backdrop support)
  const modal = document.getElementById("confirm-modal");
  const modalMsg = document.getElementById("confirm-modal-message");
  const modalCancel = document.getElementById("confirm-modal-cancel");
  const modalProceed = document.getElementById("confirm-modal-proceed");
  let pendingForm = null;

  function closeModal() {
    if (modal) modal.setAttribute("hidden", "");
    pendingForm = null;
  }

  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (event) {
      if (form.getAttribute("data-confirmed") === "true") {
        return;
      }
      event.preventDefault();
      pendingForm = form;
      if (modal && modalMsg) {
        modalMsg.textContent = form.getAttribute("data-confirm") || "Confirm this action.";
        if (modalProceed) modalProceed.textContent = form.getAttribute("data-confirm-button") || "Delete item";
        modal.removeAttribute("hidden");
        if (modalProceed) modalProceed.focus();
      }
    });
  });

  if (modalCancel) modalCancel.addEventListener("click", closeModal);
  if (modal) {
    modal.addEventListener("click", function (event) {
      if (event.target === modal) closeModal();
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") {
        if (!modal.hasAttribute("hidden")) closeModal();
        document.querySelectorAll(".drawer-backdrop:not([hidden])").forEach(function (d) {
          d.setAttribute("hidden", "");
        });
      }
    });
  }
  if (modalProceed && modal) {
    modalProceed.addEventListener("click", function () {
      if (pendingForm) {
        pendingForm.setAttribute("data-confirmed", "true");
        pendingForm.submit();
      }
    });
  }
  // Expandable circular match score breakdowns (Stories 12, 21, 24, 27)
  document.querySelectorAll("[data-match-toggle]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      const targetId = btn.getAttribute("data-match-toggle");
      const panel = document.getElementById(targetId);
      if (!panel) return;

      const willOpen = panel.hasAttribute("hidden");

      if (willOpen) {
        panel.removeAttribute("hidden");
      } else {
        panel.setAttribute("hidden", "");
      }

      btn.setAttribute("aria-expanded", willOpen ? "true" : "false");
    });
  });

  // Story 20: Async save/unsave bookmark buttons
  document.querySelectorAll("[data-async-save]").forEach(function (btn) {
    btn.addEventListener("click", async function (event) {
      event.preventDefault();
      const jobId = btn.getAttribute("data-async-save");
      btn.disabled = true;
      try {
        const resp = await apiJson("/api/jobs/" + encodeURIComponent(jobId) + "/save", "POST");
        if (resp.ok) {
          btn.textContent = resp.data.saved ? "Saved" : "Save job";
          btn.setAttribute("aria-pressed", resp.data.saved ? "true" : "false");
          showToast("success", resp.data.saved ? "Saved job to your list." : "Removed job from saved list.");
        }
      } catch (_err) {
        const form = btn.closest("form");
        if (form) form.submit();
      } finally {
        btn.disabled = false;
      }
    });
  });
  const markAllForm = document.querySelector("form[data-api-notif-read-all]");
  if (markAllForm) {
    markAllForm.addEventListener("submit", async function (event) {
      event.preventDefault();
      const resp = await apiJson("/api/notifications/read-all", "POST");
      if (resp.ok) {
        document.querySelectorAll(".notif-card").forEach(function (card) {
          card.style.borderLeft = "";
          const msg = card.querySelector(".notif-msg");
          if (msg) msg.style.fontWeight = "400";
          const readForm = card.querySelector("form[data-api-notif-read]");
          if (readForm) {
            const badge = document.createElement("span");
            badge.className = "badge badge-neutral";
            badge.textContent = "Read";
            readForm.replaceWith(badge);
          }
        });
        showToast("success", "All notifications marked as read.");
      }
    });
  }

  document.querySelectorAll("form[data-api-notif-read]").forEach(function (form) {
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      const nid = form.getAttribute("data-api-notif-read");
      const resp = await apiJson("/api/notifications/" + encodeURIComponent(nid) + "/read", "POST");
      if (resp.ok) {
        const card = form.closest(".notif-card");
        if (card) {
          card.style.borderLeft = "";
          const msg = card.querySelector(".notif-msg");
          if (msg) msg.style.fontWeight = "400";
        }
        const badge = document.createElement("span");
        badge.className = "badge badge-neutral";
        badge.textContent = "Read";
        form.replaceWith(badge);
      }
    });
  });
  // Stories 17, 18, 19, 23: Job discovery sort auto-submit
  const sortSelect = document.querySelector('form[action*="/jobs"] select[name="sort"]');
  if (sortSelect) {
    sortSelect.addEventListener("change", function () {
      const form = sortSelect.closest("form");
      if (form) form.submit();
    });
  }
  // Employer dashboard table sorting
  document.querySelectorAll("table[data-sortable-table]").forEach(function (table) {
    const tbody = table.querySelector("tbody");
    const headers = table.querySelectorAll("thead .sort-header");

    if (!tbody) return;

    headers.forEach(function (button) {
      button.addEventListener("click", function () {
        const columnIndex = button.closest("th").cellIndex;
        const rows = Array.from(tbody.querySelectorAll("tr"));

        const ascending = button.dataset.sortDirection !== "asc";

        headers.forEach(function (otherButton) {
          delete otherButton.dataset.sortDirection;
          otherButton.closest("th").removeAttribute("aria-sort");
        });

        button.dataset.sortDirection = ascending ? "asc" : "desc";
        button.closest("th").setAttribute(
          "aria-sort",
          ascending ? "ascending" : "descending"
        );

        rows.sort(function (rowA, rowB) {
          const cellA = rowA.cells[columnIndex];
          const cellB = rowB.cells[columnIndex];

          let valueA = cellA ? cellA.textContent.trim() : "";
          let valueB = cellB ? cellB.textContent.trim() : "";

          let comparison;

          if (columnIndex === 4) {
            const numberA = parseInt(valueA.match(/\d+/)?.[0] || "0", 10);
            const numberB = parseInt(valueB.match(/\d+/)?.[0] || "0", 10);
            comparison = numberA - numberB;
          } else {
            comparison = valueA.localeCompare(valueB, undefined, {
              numeric: true,
              sensitivity: "base"
            });
          }

          return ascending ? comparison : -comparison;
        });

        rows.forEach(function (row) {
          tbody.appendChild(row);
        });
      });
    });
  });

  // Story 25: Quick-add skill from guidance page
  document.querySelectorAll("form[data-api-quick-skill]").forEach(function (form) {
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      const btn = form.querySelector('button[type="submit"]');
      const name = form.querySelector('input[name="skill_name"]')?.value || "";
      const level = form.querySelector('input[name="level"]')?.value || "Beginner";
      if (btn) btn.disabled = true;
      try {
        const resp = await apiJson("/api/seeker/skills", "POST", { skill_name: name, level });
        if (resp.ok) {
          if (btn) btn.textContent = "Added";
          showToast("success", resp.data.message || "Added skill to your profile.");
        } else {
          showToast("warning", resp.data.message || "Skill already exists on your profile.");
          if (btn) btn.disabled = false;
        }
      } catch (_err) {
        form.submit();
      }
    });
  });

   // Story 30: Async Admin job moderation toggle
  document.querySelectorAll("form[data-api-job-moderate]").forEach(function (form) {
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      const jobId = form.getAttribute("data-api-job-moderate");
      const statusInput = form.querySelector('input[name="status"]');
      const reasonInput = form.querySelector('input[name="reason"]');
      const nextStatus = statusInput ? statusInput.value : "removed";
      const reason = reasonInput ? reasonInput.value : "";
      const btn = form.querySelector('button[type="submit"]');
      if (btn) btn.disabled = true;
      const resp = await apiJson("/api/admin/jobs/" + encodeURIComponent(jobId) + "/moderate", "POST", {
        status: nextStatus,
        reason: reason,
      });
      if (btn) btn.disabled = false;
      if (resp.ok) {
        const row = form.closest("tr");
        const badge = row ? row.querySelector(".job-mod-status") : null;
        if (badge) {
          badge.textContent = nextStatus;
          badge.className =
            "badge job-mod-status " + (nextStatus === "open" ? "badge-success" : "badge-danger");
        }
        if (statusInput) statusInput.value = nextStatus === "removed" ? "open" : "removed";
        if (btn) {
          btn.textContent = nextStatus === "removed" ? "Restore open" : "Remove job";
          btn.className = "btn btn-sm " + (nextStatus === "removed" ? "btn-secondary" : "btn-danger");
        }
        if (reasonInput) reasonInput.value = "";
        showToast("success", resp.data.message || "Moderation action logged.");
      } else {
        showToast("error", resp.data.message || "Moderation failed. Retry.");
      }
    });
  });

 // Story 29: Async Admin user activate/deactivate toggle
  document.querySelectorAll("form[data-api-user-toggle]").forEach(function (form) {
    form.addEventListener("submit", async function (event) {
      event.preventDefault();
      const userId = form.getAttribute("data-api-user-toggle");
      const activeInput = form.querySelector('input[name="active"]');
      const wantActive = activeInput ? activeInput.value === "1" : false;
      const btn = form.querySelector('button[type="submit"]');
      if (btn) btn.disabled = true;
      const resp = await apiJson("/api/admin/users/" + encodeURIComponent(userId) + "/toggle", "POST", {
        active: wantActive,
      });
      if (btn) btn.disabled = false;
      if (resp.ok) {
        const row = form.closest("tr");
        const badge = row ? row.querySelector(".user-status-badge") : null;
        if (badge) {
          badge.textContent = wantActive ? "Active" : "Deactivated";
          badge.className =
            "badge user-status-badge " + (wantActive ? "badge-success" : "badge-danger");
        }
        if (activeInput) activeInput.value = wantActive ? "0" : "1";
        if (btn) {
          btn.textContent = wantActive ? "Deactivate" : "Activate";
          btn.className = "btn btn-sm " + (wantActive ? "btn-danger" : "btn-secondary");
        }
        showToast("success", resp.data.message || "User status updated.");
      } else {
        showToast("error", resp.data.message || "Action failed. Retry.");
      }
    });
  });
  // Admin confirmations: deactivate/activate, remove/restore job, verify employer
  (function () {
    if (!modal || !modalMsg || !modalProceed || !modalCancel) return;
    let waiting = null;
    let approved = null;

    function question(form) {
      const value = function (name) {
        const input = form.querySelector('input[name="' + name + '"]');
        return input ? input.value : null;
      };
      if (form.hasAttribute("data-api-user-toggle")) {
        return value("active") === "1"
          ? ["Activate this user?", "Yes, activate"]
          : ["Deactivate this user?", "Yes, deactivate"];
      }
      if (form.hasAttribute("data-api-job-moderate")) {
        return value("status") === "open"
          ? ["Restore this job posting?", "Yes, restore"]
          : ["Remove this job posting?", "Yes, remove"];
      }
      if (value("verified") !== null) {
        return value("verified") === "1"
          ? ["Verify this employer?", "Yes, verify"]
          : ["Remove this employer's verification?", "Yes, remove"];
      }
      return null;
    }

    // Capture phase: runs before the form's own submit handler
    document.addEventListener("submit", function (event) {
      const form = event.target;
      if (form === approved) {
        approved = null;
        return;
      }
      const text = question(form);
      if (!text) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      waiting = form;
      modalMsg.textContent = text[0];
      modalProceed.textContent = text[1];
      modal.removeAttribute("hidden");
      modalCancel.focus();
    }, true);

    modalProceed.addEventListener("click", function () {
      const form = waiting;
      if (!form) return;
      waiting = null;
      closeModal();
      approved = form;
      form.requestSubmit();
    });
    modalCancel.addEventListener("click", function () { waiting = null; });
    modal.addEventListener("click", function (event) {
      if (event.target === modal) waiting = null;
    });
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape") waiting = null;
    });
  })();

  // Story 28: CSV validation hint for Evaluation & Taxonomy uploads
  ["pairs_csv", "taxonomy_csv"].forEach(function (id) {
    const csvInput = document.getElementById(id);
    if (!csvInput) return;
    csvInput.addEventListener("change", function () {
      const file = csvInput.files && csvInput.files[0];
      if (!file) return;
      if (!file.name.toLowerCase().endsWith(".csv")) {
        showToast("error", "Select a valid .csv file.");
        csvInput.value = "";
        return;
      }
      showToast("success", "Selected CSV: " + file.name);
    });
  });
})();