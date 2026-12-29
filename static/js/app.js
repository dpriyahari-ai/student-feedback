// Interactive UI Helpers — Student Problem Management System

document.addEventListener("DOMContentLoaded", () => {
    // 1. Category Toggle on Student Dashboard (Education Problems vs Other Activities)
    const catTabs = document.querySelectorAll("[data-cat-tab]");
    const catInput = document.getElementById("problem-category-input");
    const eduSection = document.getElementById("education-fields");
    const otherSection = document.getElementById("other-fields");
    const descArea = document.getElementById("problem-description");
    const photoLabel = document.getElementById("photo-upload-label");

    function activateCategory(cat) {
        if (!catInput) return;
        catInput.value = cat;
        catTabs.forEach((btn) => {
            btn.classList.toggle("active", btn.dataset.catTab === cat);
        });
        if (cat === "Education Problems") {
            if (eduSection) eduSection.style.display = "block";
            if (otherSection) otherSection.style.display = "none";
            if (descArea) descArea.placeholder = "Describe your subject, concept, assignment, exam, or doubt problem...";
            if (photoLabel) photoLabel.textContent = "Upload Photo (optional — notes / question screenshot)";
        } else {
            if (eduSection) eduSection.style.display = "none";
            if (otherSection) otherSection.style.display = "block";
            if (descArea) descArea.placeholder = "Describe your campus, hostel, lab, transport, or activity-related problem...";
            if (photoLabel) photoLabel.textContent = "Upload Photo (lab / campus / activity issue)";
        }
    }

    catTabs.forEach((btn) => {
        btn.addEventListener("click", () => activateCategory(btn.dataset.catTab));
    });
    if (catTabs.length > 0) activateCategory("Education Problems");

    // 2. Live Photo Preview on File Selection
    const photoInput = document.getElementById("photo-input");
    const photoPreviewWrap = document.getElementById("photo-preview-wrap");
    const photoPreviewImg = document.getElementById("photo-preview-img");
    const photoFileName = document.getElementById("photo-file-name");
    const clearPhotoBtn = document.getElementById("clear-photo-btn");

    if (photoInput && photoPreviewWrap && photoPreviewImg) {
        photoInput.addEventListener("change", () => {
            const file = photoInput.files && photoInput.files[0];
            if (file && file.type.startsWith("image/")) {
                const reader = new FileReader();
                reader.onload = (e) => {
                    photoPreviewImg.src = e.target.result;
                    photoPreviewWrap.style.display = "flex";
                    if (photoFileName) photoFileName.textContent = file.name;
                };
                reader.readAsDataURL(file);
            } else {
                photoPreviewWrap.style.display = "none";
                photoPreviewImg.src = "";
            }
        });
    }
    if (clearPhotoBtn && photoInput && photoPreviewWrap) {
        clearPhotoBtn.addEventListener("click", () => {
            photoInput.value = "";
            photoPreviewWrap.style.display = "none";
            if (photoPreviewImg) photoPreviewImg.src = "";
        });
    }

    // 3. Lightbox Modal for Viewing Uploaded Photos Full-Size
    const modal = document.getElementById("photo-lightbox");
    const modalImg = document.getElementById("lightbox-img");
    const modalCaption = document.getElementById("lightbox-caption");

    document.querySelectorAll("[data-lightbox]").forEach((el) => {
        el.addEventListener("click", (e) => {
            e.preventDefault();
            if (!modal || !modalImg) return;
            modalImg.src = el.dataset.lightbox;
            if (modalCaption) modalCaption.textContent = el.dataset.caption || "Uploaded Photo";
            modal.classList.add("open");
        });
    });

    if (modal) {
        modal.addEventListener("click", (e) => {
            if (e.target === modal || e.target.classList.contains("lightbox-close")) {
                modal.classList.remove("open");
                if (modalImg) modalImg.src = "";
            }
        });
        document.addEventListener("keydown", (e) => {
            if (e.key === "Escape") modal.classList.remove("open");
        });
    }

    // 4. Live Strong Password Rule Checker (Student Register & Admin Add Faculty)
    function bindPasswordRules(inputId, rulesId) {
        const input = document.getElementById(inputId);
        const box = document.getElementById(rulesId);
        if (!input || !box) return;
        const labels = {
            len: "8+ chars",
            upper: "Uppercase",
            lower: "Lowercase",
            num: "Number",
            spec: "Special (@#!)",
        };
        function update() {
            const v = input.value || "";
            const checks = {
                len: v.length >= 8,
                upper: /[A-Z]/.test(v),
                lower: /[a-z]/.test(v),
                num: /\d/.test(v),
                spec: /[^A-Za-z0-9]/.test(v),
            };
            Object.keys(checks).forEach((k) => {
                const el = box.querySelector(`[data-rule="${k}"]`);
                if (!el) return;
                el.classList.toggle("ok", checks[k]);
                el.innerHTML = (checks[k] ? "&#10003; " : "&#10005; ") + labels[k];
            });
        }
        input.addEventListener("input", update);
        update();
    }
    bindPasswordRules("reg-password", "reg-pw-rules");
    bindPasswordRules("fac-password", "fac-pw-rules");

    // 5. Dismiss Alert Buttons
    document.querySelectorAll(".alert-close").forEach((btn) => {
        btn.addEventListener("click", () => btn.closest(".alert")?.remove());
    });

    // 6. Priority / Emergency Switcher on Student Dashboard
    const priorityPills = document.querySelectorAll("[data-priority-pill]");
    const emBox = document.getElementById("emergency-note-box");
    const emInput = document.getElementById("emergency-note-input");

    priorityPills.forEach((pill) => {
        const radio = pill.querySelector("input[type='radio']");
        if (!radio) return;
        radio.addEventListener("change", () => {
            priorityPills.forEach((p) => p.classList.remove("active"));
            pill.classList.add("active");
            const isCrit = radio.value === "Critical";
            if (emBox) emBox.style.display = isCrit ? "block" : "none";
            if (emInput && isCrit) emInput.focus();
        });
    });

    // 7. Faculty Real-Time Emergency Notification Center & Quiet Clear
    const facultyRoot = document.querySelector("[data-faculty-portal='1']");
    if (facultyRoot) {
        const bellBtn = document.getElementById("notif-bell-btn");
        const notifPanel = document.getElementById("notif-panel");
        const notifBadge = document.getElementById("notif-badge");
        const notifList = document.getElementById("notif-list");
        const clearAllBtn = document.getElementById("notif-clear-all-btn");
        const toastStack = document.getElementById("emergency-toast-stack");
        const enableAlertsBtn = document.getElementById("enable-desktop-alerts-btn");

        const seenToastIds = new Set();
        document.querySelectorAll("[data-notif-id]").forEach((el) => {
            seenToastIds.add(Number(el.dataset.notifId));
        });

        function escHtml(str) {
            return String(str || "")
                .replace(/&/g, "&amp;")
                .replace(/</g, "&lt;")
                .replace(/>/g, "&gt;")
                .replace(/"/g, "&quot;");
        }

        function playAlertChime() {
            try {
                const Ctx = window.AudioContext || window.webkitAudioContext;
                if (!Ctx) return;
                const ctx = new Ctx();
                const osc = ctx.createOscillator();
                const gain = ctx.createGain();
                osc.type = "sine";
                osc.frequency.setValueAtTime(740, ctx.currentTime);
                osc.frequency.setValueAtTime(980, ctx.currentTime + 0.14);
                gain.gain.setValueAtTime(0.08, ctx.currentTime);
                gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.38);
                osc.connect(gain);
                gain.connect(ctx.destination);
                osc.start();
                osc.stop(ctx.currentTime + 0.4);
            } catch (_e) {
                // Browser autoplay policy may block before user gesture
            }
        }

        function showDesktopNotification(n) {
            if ("Notification" in window && Notification.permission === "granted") {
                try {
                    new Notification(`🚨 Student Emergency: ${n.student_name} (${n.student_id})`, {
                        body: n.emergency_note || n.description,
                        tag: `em-${n.id}`,
                    });
                } catch (_e) {}
            }
        }

        function showEmergencyToast(n) {
            if (!toastStack) return;
            const toast = document.createElement("div");
            toast.className = "emergency-toast";
            toast.innerHTML = `
                <div class="emergency-toast-body">
                    <div class="emergency-toast-title">&#128680; Emergency: ${escHtml(n.student_name)} (${escHtml(n.student_id)})</div>
                    <div>${escHtml(n.emergency_note || n.description)}</div>
                    <div style="opacity:0.8;font-size:11px;margin-top:4px;">Problem #${n.problem_id} &bull; ${escHtml(n.category)}</div>
                </div>
                <button type="button" class="emergency-toast-close" title="Dismiss">&times;</button>
            `;
            toast.querySelector(".emergency-toast-close").addEventListener("click", () => {
                toast.remove();
            });
            toastStack.prepend(toast);
            setTimeout(() => toast.remove(), 14000);
        }

        function renderNotifications(data) {
            const count = data.unread_count || 0;
            if (notifBadge) {
                notifBadge.textContent = String(count);
                notifBadge.style.display = count > 0 ? "flex" : "none";
            }
            if (bellBtn) {
                bellBtn.classList.toggle("has-unread", count > 0);
            }
            if (!notifList) return;
            const items = data.notifications || [];
            if (items.length === 0) {
                notifList.innerHTML = '<div class="notif-empty">No active emergency alerts &#10003;</div>';
                return;
            }
            notifList.innerHTML = items.map((n) => `
                <div class="notif-item ${n.is_read ? "" : "unread"}" data-notif-id="${n.id}">
                    <div class="notif-item-body">
                        <div class="notif-item-title">&#128680; ${escHtml(n.student_name)} <span class="badge badge-primary" style="font-size:10px;padding:1px 6px;">${escHtml(n.student_id)}</span></div>
                        <div class="notif-item-note">${escHtml(n.emergency_note || n.description)}</div>
                        <div class="notif-item-time">#${n.problem_id} &bull; ${escHtml(n.category)} &bull; ${escHtml(n.created_at)}</div>
                    </div>
                    <button type="button" class="notif-dismiss-btn" data-dismiss-notif="${n.id}" title="Clear alert quietly">&times;</button>
                </div>
            `).join("");
        }

        async function pollNotifications() {
            try {
                const res = await fetch("/faculty/api/notifications", { cache: "no-store" });
                if (!res.ok) return;
                const data = await res.json();
                const items = data.notifications || [];
                let newEmergencyFound = false;
                items.forEach((n) => {
                    if (!seenToastIds.has(n.id)) {
                        seenToastIds.add(n.id);
                        if (!n.is_read) {
                            newEmergencyFound = true;
                            showEmergencyToast(n);
                            showDesktopNotification(n);
                        }
                    }
                });
                if (newEmergencyFound) {
                    playAlertChime();
                }
                renderNotifications(data);
            } catch (_e) {}
        }

        // Toggle dropdown panel
        if (bellBtn && notifPanel) {
            bellBtn.addEventListener("click", async (e) => {
                e.stopPropagation();
                const opening = !notifPanel.classList.contains("open");
                notifPanel.classList.toggle("open", opening);
                if (opening) {
                    await fetch("/faculty/api/notifications/read", { method: "POST" });
                    if (notifBadge) notifBadge.style.display = "none";
                    bellBtn.classList.remove("has-unread");
                }
            });
            document.addEventListener("click", (e) => {
                if (!notifPanel.contains(e.target) && !bellBtn.contains(e.target)) {
                    notifPanel.classList.remove("open");
                }
            });
        }

        // Dismiss a single notification silently
        if (notifList) {
            notifList.addEventListener("click", async (e) => {
                const btn = e.target.closest("[data-dismiss-notif]");
                if (!btn) return;
                const id = btn.dataset.dismissNotif;
                const row = btn.closest("[data-notif-id]");
                await fetch(`/faculty/api/notifications/${id}/dismiss`, { method: "POST" });
                if (row) {
                    row.classList.add("quiet-fade-out");
                    setTimeout(() => pollNotifications(), 220);
                }
            });
        }

        // Clear ALL notifications silently
        if (clearAllBtn) {
            clearAllBtn.addEventListener("click", async () => {
                await fetch("/faculty/api/notifications/clear", { method: "POST" });
                renderNotifications({ unread_count: 0, notifications: [] });
            });
        }

        // Enable Browser Desktop Alerts
        if (enableAlertsBtn) {
            if ("Notification" in window && Notification.permission === "granted") {
                enableAlertsBtn.textContent = "🔔 Alerts On";
                enableAlertsBtn.disabled = true;
            }
            enableAlertsBtn.addEventListener("click", async () => {
                if (!("Notification" in window)) {
                    alert("Browser desktop notifications are not supported on this browser.");
                    return;
                }
                const perm = await Notification.requestPermission();
                if (perm === "granted") {
                    enableAlertsBtn.textContent = "🔔 Alerts On";
                    enableAlertsBtn.disabled = true;
                }
            });
        }

        // Quietly hide/clear a single problem card from Faculty view (no page reload, Admin safe)
        document.querySelectorAll("[data-quiet-hide]").forEach((btn) => {
            btn.addEventListener("click", async () => {
                const pid = btn.dataset.quietHide;
                const card = document.getElementById(`faculty-problem-card-${pid}`);
                const res = await fetch(`/faculty/problem/${pid}/hide`, {
                    method: "POST",
                    headers: { "X-Requested-With": "XMLHttpRequest" },
                });
                if (res.ok && card) {
                    card.classList.add("quiet-fade-out");
                    setTimeout(() => card.remove(), 220);
                }
            });
        });

        // Start silent background polling every 5 seconds
        setInterval(pollNotifications, 5000);
    }
});
