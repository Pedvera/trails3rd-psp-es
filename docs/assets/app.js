/* Trails 3rd ES — interacciones del sitio (visor de guion y reporte de erratas). */
(function () {
  "use strict";

  const REPO = "https://github.com/Pedvera/trails3rd-psp-es";
  const ISSUE_BASE = REPO + "/issues/new";
  const KIND_LABEL = {
    m: "Historia principal",
    t: "Puertas / episodios",
    u: "Escenas",
    c: "Misiones / escenas",
    r: "Registros",
    e: "Prólogo / epílogo",
    p: "Escenas",
    a: "Escenas"
  };

  function kindOf(file) {
    return KIND_LABEL[file.charAt(0).toLowerCase()] || "Guion";
  }

  function issueUrl(title, body) {
    const params = new URLSearchParams();
    params.set("title", title);
    params.set("body", body);
    return ISSUE_BASE + "?" + params.toString();
  }

  /* ---------- Visor de guion ---------- */
  const grid = document.getElementById("script-grid");
  if (grid) {
    const search = document.getElementById("script-search");
    const chips = Array.from(document.querySelectorAll("#script-chips .chip"));
    const count = document.getElementById("results-count");
    const dialog = document.getElementById("script-dialog");
    const dialogTitle = document.getElementById("dialog-title");
    const dialogMeta = document.getElementById("dialog-meta");
    const dialogBody = document.getElementById("dialog-body");
    const dialogClose = document.getElementById("dialog-close");

    let scripts = [];
    let activePrefix = "all";
    let query = "";

    function appendFormatted(target, raw) {
      const token = /(#[0-9A-Za-z]+|\\x[0-9A-Fa-f]{2})/g;
      let last = 0;
      let match;
      while ((match = token.exec(raw)) !== null) {
        if (match.index > last) target.appendChild(document.createTextNode(raw.slice(last, match.index)));
        if (match[0] === "\\x01") {
          target.appendChild(document.createElement("br"));
        } else {
          const span = document.createElement("span");
          span.className = "ctl";
          span.textContent = match[0];
          target.appendChild(span);
        }
        last = token.lastIndex;
      }
      if (last < raw.length) target.appendChild(document.createTextNode(raw.slice(last)));
    }

    function reportHref(file, key, text) {
      const title = "Errata ES: " + file + " (" + key + ")";
      const body = [
        "## Archivo",
        file,
        "",
        "## Clave",
        key,
        "",
        "## Texto actual",
        "```",
        text,
        "```",
        "",
        "## Corrección propuesta",
        "(escribe aquí el texto propuesto o describe el problema)",
        "",
        "## Notas",
        "(opcional: contexto, captura, número de línea)"
      ].join("\n");
      return issueUrl(title, body);
    }

    function renderGrid() {
      const q = query.trim().toLowerCase();
      const filtered = scripts.filter((s) => {
        if (activePrefix !== "all" && s.file.charAt(0).toLowerCase() !== activePrefix) return false;
        if (!q) return true;
        if (s.file.toLowerCase().includes(q)) return true;
        if ((s.scope || "").toLowerCase().includes(q)) return true;
        return s.strings.some((line) => line.text.toLowerCase().includes(q));
      });

      grid.replaceChildren();
      count.textContent = "Mostrando " + filtered.length + " de " + scripts.length + " scripts traducidos.";

      if (!filtered.length) {
        const empty = document.createElement("p");
        empty.className = "empty-state";
        empty.textContent = "No hay scripts que coincidan con la búsqueda.";
        grid.appendChild(empty);
        return;
      }

      for (const s of filtered) {
        const card = document.createElement("button");
        card.type = "button";
        card.className = "script-card";
        card.setAttribute("aria-label", "Abrir " + s.file);

        const file = document.createElement("span");
        file.className = "script-file";
        file.textContent = s.file;

        const kind = document.createElement("span");
        kind.className = "script-kind";
        kind.textContent = kindOf(s.file);

        const c = document.createElement("span");
        c.className = "script-count";
        c.textContent = s.strings.length + " cadenas";

        const meta = document.createElement("span");
        meta.className = "script-meta";
        meta.append(kind, c);

        const status = document.createElement("span");
        status.className = "script-meta";
        status.textContent = "Borrador IA · pendiente de revisión humana";

        card.append(file, meta, status);
        card.addEventListener("click", () => openScript(s.file));
        grid.appendChild(card);
      }
    }

    function openScript(file) {
      const s = scripts.find((item) => item.file === file);
      if (!s) return;
      dialogTitle.textContent = s.file;
      dialogMeta.textContent = kindOf(s.file) + " · " + s.strings.length + " cadenas · borrador IA pendiente de revisión humana";
      dialogBody.replaceChildren();

      for (const line of s.strings) {
        const item = document.createElement("article");
        item.className = "line-item";

        const top = document.createElement("div");
        top.className = "line-top";

        const key = document.createElement("span");
        key.className = "line-key";
        key.textContent = line.key;

        const link = document.createElement("a");
        link.className = "report-link";
        link.textContent = "Reportar esta línea ↗";
        link.target = "_blank";
        link.rel = "noopener noreferrer";
        link.href = reportHref(s.file, line.key, line.text);

        top.append(key, link);

        const text = document.createElement("div");
        text.className = "line-text";
        appendFormatted(text, line.text);

        item.append(top, text);
        dialogBody.appendChild(item);
      }

      if (typeof dialog.showModal === "function") {
        dialog.showModal();
      } else {
        dialog.setAttribute("open", "");
      }
      try {
        history.replaceState(null, "", "#" + encodeURIComponent(s.file));
      } catch (e) { /* sin historial */ }
      dialogBody.scrollTop = 0;
    }

    function closeDialog() {
      if (typeof dialog.close === "function") dialog.close();
      else dialog.removeAttribute("open");
      try { history.replaceState(null, "", location.pathname + location.search); } catch (e) {}
    }

    dialogClose.addEventListener("click", closeDialog);
    dialog.addEventListener("click", (ev) => {
      if (ev.target === dialog) closeDialog();
    });
    dialog.addEventListener("close", () => {
      try { history.replaceState(null, "", location.pathname + location.search); } catch (e) {}
    });

    search.addEventListener("input", () => {
      query = search.value;
      renderGrid();
    });

    chips.forEach((chip) => {
      chip.addEventListener("click", () => {
        activePrefix = chip.dataset.prefix || "all";
        chips.forEach((c) => c.setAttribute("aria-pressed", String(c === chip)));
        renderGrid();
      });
    });

    fetch("data/scripts.json")
      .then((res) => {
        if (!res.ok) throw new Error("No se pudo cargar scripts.json");
        return res.json();
      })
      .then((data) => {
        scripts = Array.isArray(data) ? data : (data.scripts || []);
        renderGrid();
        const hash = decodeURIComponent(location.hash.replace(/^#/, ""));
        if (hash && scripts.some((s) => s.file === hash)) openScript(hash);
      })
      .catch((err) => {
        count.textContent = "No se pudo cargar el índice de guiones. Probá recargar la página.";
        const p = document.createElement("p");
        p.className = "empty-state";
        p.textContent = String(err.message || err);
        grid.appendChild(p);
      });
  }

  /* ---------- Formulario de errata en Colaborar ---------- */
  const reportForm = document.getElementById("report-form");
  if (reportForm) {
    reportForm.addEventListener("submit", (ev) => {
      ev.preventDefault();
      const file = document.getElementById("report-file").value.trim();
      const key = document.getElementById("report-key").value.trim();
      const current = document.getElementById("report-current").value.trim();
      const proposal = document.getElementById("report-proposal").value.trim();
      const title = "Errata ES: " + (file || "texto") + (key ? " (" + key + ")" : "");
      const body = [
        "## Archivo",
        file || "(indicar archivo, p. ej. m5513.bin)",
        "",
        "## Clave / línea",
        key || "(opcional: p. ej. m5513.bin:2913)",
        "",
        "## Texto actual",
        "```",
        current || "(pegar el texto actual)",
        "```",
        "",
        "## Corrección propuesta",
        proposal || "(escribir el texto propuesto o describir el problema)",
        "",
        "## Notas",
        "(opcional: captura, contexto, número de línea)"
      ].join("\n");
      const url = issueUrl(title, body);
      window.open(url, "_blank", "noopener,noreferrer");
    });
  }

  /* ---------- Movimiento editorial: scroll reveal, progreso de lectura y parallax ---------- */
  const reduceMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const revealEls = Array.from(document.querySelectorAll(".reveal"));
  if (!reduceMotion && "IntersectionObserver" in window && revealEls.length) {
    const io = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          entry.target.classList.add("is-visible");
          io.unobserve(entry.target);
        }
      }
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    revealEls.forEach((el) => io.observe(el));
  } else {
    revealEls.forEach((el) => el.classList.add("is-visible"));
  }

  const progressBar = document.getElementById("read-progress");
  const heroBg = document.querySelector(".hero-bg");
  let ticking = false;
  function onScrollFrame() {
    ticking = false;
    const scrollTop = window.scrollY || document.documentElement.scrollTop || 0;
    if (progressBar && !reduceMotion) {
      const max = document.documentElement.scrollHeight - window.innerHeight;
      const ratio = max > 0 ? Math.min(1, Math.max(0, scrollTop / max)) : 0;
      progressBar.style.transform = "scaleX(" + ratio.toFixed(4) + ")";
    }
    if (heroBg && !reduceMotion && scrollTop < window.innerHeight * 1.2) {
      heroBg.style.setProperty("--hero-shift", (scrollTop * 0.08).toFixed(2));
    }
  }
  function requestScrollFrame() {
    if (!ticking) {
      ticking = true;
      window.requestAnimationFrame(onScrollFrame);
    }
  }
  if (!reduceMotion) {
    window.addEventListener("scroll", requestScrollFrame, { passive: true });
    window.addEventListener("resize", requestScrollFrame);
    requestScrollFrame();
  } else if (progressBar) {
    progressBar.style.display = "none";
  }

})();
