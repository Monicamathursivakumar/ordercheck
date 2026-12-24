document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll(".metric,.panel,.product-card,.budget-card,.approval-card").forEach((element, index) => {
    element.classList.add("reveal");
    element.style.transitionDelay = `${Math.min(index * 35, 210)}ms`;
  });
  const observer = new IntersectionObserver(entries => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add("visible");
        observer.unobserve(entry.target);
      }
    });
  }, {threshold: 0.08});
  document.querySelectorAll(".reveal").forEach(element => observer.observe(element));

  const path = window.location.pathname;
  document.querySelectorAll(".side-nav a").forEach(link => {
    link.setAttribute("aria-label", link.textContent.trim());
    link.title = link.textContent.trim();
    if (link.getAttribute("href") === path) link.classList.add("active");
  });

  window.addEventListener("pointermove", event => {
    document.body.style.setProperty("--cursor-x", `${event.clientX}px`);
    document.body.style.setProperty("--cursor-y", `${event.clientY}px`);
  }, {passive:true});

  const sidebar = document.getElementById("sidebar");
  const toggle = document.getElementById("sidebar-toggle");
  const collapsed = localStorage.getItem("ordercheck-sidebar") === "collapsed";
  if (collapsed) document.body.classList.add("sidebar-collapsed");
  if (toggle) toggle.addEventListener("click", () => {
    if (window.innerWidth <= 820) {
      sidebar.classList.toggle("open");
      toggle.setAttribute("aria-expanded", sidebar.classList.contains("open"));
    } else {
      document.body.classList.toggle("sidebar-collapsed");
      localStorage.setItem("ordercheck-sidebar", document.body.classList.contains("sidebar-collapsed") ? "collapsed" : "expanded");
      toggle.setAttribute("aria-expanded", String(!document.body.classList.contains("sidebar-collapsed")));
    }
  });

  const password = document.getElementById("password");
  const passwordToggle = document.getElementById("toggle-password");
  if (password && passwordToggle) passwordToggle.addEventListener("click", () => {
    password.type = password.type === "password" ? "text" : "password";
    passwordToggle.textContent = password.type === "password" ? "Show" : "Hide";
  });

  const theme = localStorage.getItem("ordercheck-theme");
  if (theme === "dark") document.body.classList.add("dark");
  document.querySelectorAll(".theme-toggle").forEach(button => button.addEventListener("click", () => {
    document.body.classList.toggle("dark");
    localStorage.setItem("ordercheck-theme", document.body.classList.contains("dark") ? "dark" : "light");
  }));

  const palette = document.getElementById("command-palette");
  const paletteInput = document.getElementById("palette-query");
  const paletteLinks = [...document.querySelectorAll("#palette-options a, #palette-options button")];
  let selectedPaletteIndex = 0;
  const openPalette = () => {
    if (!palette) {
      document.querySelector(".global-search input")?.focus();
      return;
    }
    palette.showModal();
    paletteInput?.focus();
    selectedPaletteIndex = 0;
    updatePaletteSelection();
  };
  const closePalette = () => palette?.close();
  const updatePaletteSelection = () => paletteLinks.forEach((item, index) => item.classList.toggle("selected", index === selectedPaletteIndex));
  paletteInput?.addEventListener("input", () => {
    const query = paletteInput.value.trim().toLowerCase();
    paletteLinks.forEach(item => {
      item.hidden = Boolean(query) && !item.textContent.toLowerCase().includes(query);
    });
    selectedPaletteIndex = 0;
    updatePaletteSelection();
  });
  palette?.addEventListener("click", event => {
    if (event.target === palette) closePalette();
  });
  document.querySelector(".palette-theme")?.addEventListener("click", () => {
    document.querySelector(".theme-toggle")?.click();
    closePalette();
  });
  document.addEventListener("keydown", event => {
    if (event.ctrlKey && event.key.toLowerCase() === "k") {
      event.preventDefault();
      if (palette?.open) closePalette();
      else openPalette();
      return;
    }
    if (!palette?.open) return;
    const visible = paletteLinks.filter(item => !item.hidden);
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      if (!visible.length) return;
      const delta = event.key === "ArrowDown" ? 1 : -1;
      selectedPaletteIndex = (selectedPaletteIndex + delta + visible.length) % visible.length;
      paletteLinks.forEach(item => item.classList.remove("selected"));
      visible[selectedPaletteIndex]?.classList.add("selected");
    } else if (event.key === "Enter" && document.activeElement === paletteInput) {
      event.preventDefault();
      if (paletteInput.value.trim()) {
        const query = paletteInput.value.trim().toLowerCase();
        const matchingCommand = visible.find(item => item.textContent.toLowerCase().includes(query));
        if (matchingCommand) matchingCommand.click();
        else palette.querySelector("form")?.requestSubmit();
      } else {
        visible[selectedPaletteIndex]?.click();
      }
    }
  });

  document.querySelectorAll(".add-cart-js").forEach(button => button.addEventListener("click", async () => {
    const response = await fetch("/api/cart/items", {
      method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({product_id: button.dataset.productId, quantity: 1})
    });
    if (response.ok) {
      button.textContent = "Added";
      setTimeout(() => button.textContent = "Add to cart", 1200);
    } else {
      const data = await response.json();
      alert(data.error || "Could not add product");
    }
  }));

  document.querySelectorAll(".cart-quantity").forEach(input => input.addEventListener("change", async () => {
    const row = input.closest(".cart-row");
    await fetch(`/api/cart/items/${row.dataset.itemId}`, {
      method: "PATCH", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({quantity: Number(input.value)})
    }).then(response => {
      if (response.ok) location.reload();
      else response.json().then(data => alert(data.error));
    });
  }));

  document.querySelectorAll(".remove-cart").forEach(button => button.addEventListener("click", async () => {
    const row = button.closest(".cart-row");
    const response = await fetch(`/api/cart/items/${row.dataset.itemId}`, {method: "DELETE"});
    if (response.ok) location.reload();
  }));

  document.getElementById("mark-all-read")?.addEventListener("click", async () => {
    await fetch("/notifications/read", {method: "POST"});
    location.reload();
  });

  const analytics = document.getElementById("analytics-data");
  if (analytics && window.Chart) {
    const data = JSON.parse(analytics.textContent);
    const compactMoney = value => window.OrderCheckCurrency.formatCompactPaise(value);
    const exactMoney = value => window.OrderCheckCurrency.formatPaise(Math.round(value));
    const common = {
      responsive: true,
      maintainAspectRatio: false,
      animation: {duration: 650, easing: "easeOutQuart"},
      plugins: {
        legend: {display: false},
        tooltip: {callbacks: {label: context => `${context.dataset.label || context.label}: ${exactMoney(context.raw)}`}}
      },
      interaction: {intersect: false, mode: "index"}
    };
    const makeChart = (id, config) => {
      const canvas = document.getElementById(id);
      if (canvas) return new Chart(canvas, config);
      return null;
    };
    const monthLabel = value => {
      if (!value) return "";
      const [year, month] = value.split("-");
      return new Date(Number(year), Number(month) - 1, 1).toLocaleDateString("en-IN", {month: "short", year: "numeric"});
    };
    makeChart("spending-chart", {
      type: "line",
      data: {
        labels: data.monthly.map(x => monthLabel(x.month)),
        datasets: [{
          label: "Spend", data: data.monthly.map(x => x.amount),
          borderColor: "#0d9488", backgroundColor: "rgba(13,148,136,.11)",
          borderWidth: 3, pointRadius: 3, pointHoverRadius: 6,
          tension: .38, fill: true
        }]
      },
      options: {
        ...common,
        scales: {
          x: {grid: {display: false}, ticks: {color: "#718096"}},
          y: {beginAtZero: true, grid: {color: "rgba(148,163,184,.16)"},
            ticks: {color: "#718096", callback: value => compactMoney(value)}}
        }
      }
    });
    makeChart("department-chart", {
      type: "bar",
      data: {
        labels: data.departments.map(x => x.name),
        datasets: [
          {label: "Spend", data: data.departments.map(x => x.spend), backgroundColor: "#0d9488", borderRadius: 6, barThickness: 12},
          {label: "Allocated", data: data.departments.map(x => x.allocated), backgroundColor: "#d8e4ee", borderRadius: 6, barThickness: 12}
        ]
      },
      options: {
        ...common, indexAxis: "y",
        plugins: {...common.plugins, legend: {display: true, position: "bottom", labels: {usePointStyle: true, boxWidth: 7}}},
        scales: {
          x: {beginAtZero: true, grid: {color: "rgba(148,163,184,.16)"}, ticks: {color: "#718096", callback: value => compactMoney(value)}},
          y: {grid: {display: false}, ticks: {color: "#718096"}}
        }
      }
    });
    const statusLabels = Object.keys(data.statuses);
    const statusChart = makeChart("status-chart", {
      type: "doughnut",
      data: {labels: statusLabels, datasets: [{data: statusLabels.map(key => data.statuses[key]), backgroundColor: ["#0d9488","#6478e8","#f4a340","#df6672","#b5c4d2","#b69be8"], borderWidth: 0, hoverOffset: 6}]},
      options: {
        ...common, cutout: "72%",
        plugins: {...common.plugins, legend: {display: false}},
        onClick: (event, elements) => {
          if (elements.length) filterAnalyticsRows(statusLabels[elements[0].index]);
        }
      }
    });
    const legend = document.getElementById("status-legend");
    if (legend && statusChart) {
      legend.innerHTML = statusLabels.map((label, index) =>
        `<button type="button" class="legend-item" data-status="${label}"><i style="--legend-color:${statusChart.data.datasets[0].backgroundColor[index]}"></i>${label}<strong>${data.statuses[label]}</strong></button>`
      ).join("");
      legend.querySelectorAll("[data-status]").forEach(button => button.addEventListener("click", () => filterAnalyticsRows(button.dataset.status)));
    }
    const categoryLabels = data.categories.map(x => x.name);
    makeChart("category-chart", {
      type: "bar",
      data: {labels: categoryLabels, datasets: [{label: "Spend", data: data.categories.map(x => x.amount), backgroundColor: "#7285e8", borderRadius: 6, barThickness: 14}]},
      options: {...common,indexAxis:"y",scales:{x:{beginAtZero:true,grid:{color:"rgba(148,163,184,.16)"},ticks:{color:"#718096",callback:value=>compactMoney(value)}},y:{grid:{display:false},ticks:{color:"#718096"}}}}
    });
    const riskLabels = Object.keys(data.risks);
    makeChart("risk-chart", {
      type: "doughnut",
      data: {labels:riskLabels,datasets:[{data:riskLabels.map(key=>data.risks[key]),backgroundColor:["#19a983","#e5ad3b","#ee8550","#dd5f68"],borderWidth:0,hoverOffset:6}]},
      options:{...common,cutout:"72%",plugins:{...common.plugins,legend:{display:true,position:"bottom",labels:{usePointStyle:true,boxWidth:7}}}}
    });
  }

  function filterAnalyticsRows(status) {
    const rows = document.querySelectorAll(".data-accessible tbody tr[data-order-status]");
    rows.forEach(row => {
      const rowStatus = row.dataset.orderStatus;
      const matches = status === "Approved" ? rowStatus === "Approved" : rowStatus === status;
      row.hidden = !matches;
    });
    document.querySelector(".data-accessible")?.scrollIntoView({behavior:"smooth",block:"nearest"});
  }

  const rangeSelect = document.getElementById("analytics-range");
  const customDates = document.querySelectorAll(".custom-date");
  const updateCustomDates = () => customDates.forEach(label => {
    const isCustom = rangeSelect?.value === "custom";
    label.classList.toggle("is-visible", isCustom);
    const input = label.querySelector("input");
    if (input) input.required = Boolean(isCustom);
  });
  rangeSelect?.addEventListener("change", updateCustomDates);
  updateCustomDates();

  const presentationToggle = document.getElementById("presentation-toggle");
  const presentationExit = document.getElementById("presentation-exit");
  const setPresentation = enabled => {
    document.body.classList.toggle("presentation-mode", enabled);
    if (presentationExit) presentationExit.style.display = enabled ? "block" : "none";
  };
  presentationToggle?.addEventListener("click", () => setPresentation(true));
  presentationExit?.querySelector("button")?.addEventListener("click", () => setPresentation(false));
  document.addEventListener("keydown", event => {
    if (event.key === "Escape") setPresentation(false);
  });
});
