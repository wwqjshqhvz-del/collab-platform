(function () {
  const LS_TOKEN_KEY = "auth_token";

  const msg = document.getElementById("msg");
  const logoutBtn = document.getElementById("logoutBtn");

  const pName = document.getElementById("pName");
  const pEmail = document.getElementById("pEmail");
  const pUniversity = document.getElementById("pUniversity");
  const pVerified = document.getElementById("pVerified");

  // NEW: summary/recent nodes
  const summaryCard = document.getElementById("summaryCard");
  const sumProjects = document.getElementById("sumProjects");
  const sumOpenMilestones = document.getElementById("sumOpenMilestones");
  const sumUnread = document.getElementById("sumUnread");
  const recentProjects = document.getElementById("recentProjects");
  const recentMilestones = document.getElementById("recentMilestones");

  const feedList = document.getElementById("feedList"); // NEW

  function setMsg(text, type) {
    if (!msg) return;
    msg.textContent = text || "";
    msg.dataset.type = type || "";
  }

  function getToken() {
    return localStorage.getItem(LS_TOKEN_KEY) || "";
  }

  async function fetchJSON(url, token) {
    const res = await fetch(url, {
      headers: { Authorization: `Bearer ${token}` },
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.error || "Unauthorized");
    return data;
  }

  async function fetchMe(token) {
    const data = await fetchJSON("/me", token);
    return data.user;
  }

  async function fetchSummary(token) {
    return fetchJSON("/dashboard/summary", token);
  }

  async function fetchFeed(token) {
    return fetchJSON("/feed", token);
  }

  function renderUser(user) {
    const fullName = [user.name, user.lastName].filter(Boolean).join(" ");
    pName.textContent = fullName || "—";
    pEmail.textContent = user.email || "—";
    pUniversity.textContent = user.university || "—";
    pVerified.textContent = user.emailVerified ? "Yes" : "No";
  }

  function esc(s) {
    return String(s ?? "")
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;")
      .replaceAll("'", "&#039;");
  }

  function renderRecent(container, items, kind) {
    if (!container) return;
    container.innerHTML = "";

    if (!items || items.length === 0) {
      container.innerHTML = `<div class="stack__item"><div class="stack__p muted">No ${kind} yet.</div></div>`;
      return;
    }

    for (const it of items) {
      const title = esc(it.title || "Untitled");
      const meta =
        kind === "milestones"
          ? esc(it.status || "")
          : esc(it.visibility || "");

      const el = document.createElement("div");
      el.className = "stack__item";
      el.innerHTML = `
        <div class="stack__h">${title}</div>
        <div class="stack__p muted">${meta}</div>
      `;
      container.appendChild(el);
    }
  }

  function renderSummary(summary) {
    if (!summary || !summary.counts) return;

    summaryCard && (summaryCard.hidden = false);

    if (sumProjects) sumProjects.textContent = summary.counts.projects ?? "0";
    if (sumOpenMilestones) sumOpenMilestones.textContent = summary.counts.openMilestones ?? "0";
    if (sumUnread) sumUnread.textContent = summary.counts.unreadNotifications ?? "0";

    renderRecent(recentProjects, summary.recent?.projects || [], "projects");
    renderRecent(recentMilestones, summary.recent?.milestones || [], "milestones");
  }

  function timeAgo(iso) {
    if (!iso) return "";
    const t = new Date(iso).getTime();
    const d = Date.now() - t;
    const m = Math.floor(d / 60000);
    if (m < 1) return "just now";
    if (m < 60) return `${m} min ago`;
    const h = Math.floor(m / 60);
    if (h < 24) return `${h} hr ago`;
    const days = Math.floor(h / 24);
    return `${days} d ago`;
  }

  function renderFeed(items) {
    if (!feedList) return;
    feedList.innerHTML = "";

    if (!items || items.length === 0) {
      feedList.innerHTML = `
        <article class="post">
          <div class="post__meta">
            <span class="sub">Feed</span><span class="sep">•</span>
            <span class="muted">No posts yet</span>
          </div>
          <h2 class="post__title">Create your first update</h2>
          <p class="post__text muted">POST /posts to add a feed item (UI composer can be added next).</p>
        </article>
      `;
      return;
    }

    for (const p of items) {
      const authorName = [p.author?.name, p.author?.lastName].filter(Boolean).join(" ") || "Unknown";
      const uni = p.author?.university ? ` • ${esc(p.author.university)}` : "";
      const topic = esc(p.topic || "general");
      const title = esc(p.title || "");
      const body = p.body ? `<p class="post__text muted">${esc(p.body)}</p>` : "";
      const when = timeAgo(p.createdAt);

      const up = p.counts?.upvotes ?? 0;
      const com = p.counts?.comments ?? 0;

      const el = document.createElement("article");
      el.className = "post";
      el.innerHTML = `
        <div class="post__meta">
          <span class="sub">/r/${topic}</span>
          <span class="sep">•</span>
          <span class="muted">${esc(when)} • ${esc(authorName)}${uni}</span>
        </div>
        <h2 class="post__title">${title}</h2>
        ${body}
        <div class="post__actions">
          <button class="chipbtn" type="button">↑ ${esc(up)}</button>
          <button class="chipbtn" type="button">💬 ${esc(com)}</button>
          <button class="chipbtn" type="button">Share</button>
        </div>
      `;
      feedList.appendChild(el);
    }
  }

  async function init() {
    const token = getToken();
    if (!token) {
      window.location.replace("/signin");
      return;
    }

    setMsg("Loading dashboard...", "info");
    try {
      const [user, summary, feed] = await Promise.all([
        fetchMe(token),
        fetchSummary(token),
        fetchFeed(token),
      ]);

      renderUser(user);
      renderSummary(summary);
      renderFeed(feed.items || []);

      setMsg("", "");
    } catch (e) {
      setMsg("Session expired. Please sign in again.", "error");
      localStorage.removeItem(LS_TOKEN_KEY);
      setTimeout(() => window.location.replace("/signin"), 600);
    }
  }

  logoutBtn?.addEventListener("click", () => {
    localStorage.removeItem(LS_TOKEN_KEY);
    window.location.replace("/signin");
  });

  init();
})();
