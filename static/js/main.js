document.addEventListener("DOMContentLoaded", function () {
  const sidebar = document.getElementById("sidebar");
  const content = document.getElementById("content");
  const toggleSidebarBtn = document.getElementById("toggleSidebar");
  const themeToggle = document.getElementById("themeToggle");
  const body = document.getElementById("appBody");

  // ensure elements exist
  if (!sidebar || !content || !toggleSidebarBtn || !themeToggle || !body) return;

  // Smooth transitions (apply after short delay to avoid CSS flash)
  setTimeout(() => {
    sidebar.style.transition = "margin-left 0.32s cubic-bezier(.2,.8,.2,1), width 0.32s";
    content.style.transition = "margin-left 0.32s cubic-bezier(.2,.8,.2,1)";
  }, 80);

  // --- INITIAL THEME STATE ---
  const savedTheme = localStorage.getItem("theme");
  if (savedTheme === "light") {
    body.classList.remove("dark-mode");
    themeToggle.innerHTML = '<i class="bi bi-brightness-high"></i>';
  } else {
    body.classList.add("dark-mode");
    themeToggle.innerHTML = '<i class="bi bi-moon-stars"></i>';
  }

  // --- THEME TOGGLE ---
  themeToggle.addEventListener("click", function () {
    body.classList.toggle("dark-mode");
    const isDark = body.classList.contains("dark-mode");
    themeToggle.innerHTML = isDark ? '<i class="bi bi-moon-stars"></i>' : '<i class="bi bi-brightness-high"></i>';
    localStorage.setItem("theme", isDark ? "dark" : "light");
  });

  // --- SIDEBAR TOGGLE (works both ways) ---
  // Keep an explicit collapsed flag so styles don't drift
  let collapsed = false;

  const setCollapsed = (state) => {
    collapsed = !!state;
    if (collapsed) {
      sidebar.style.marginLeft = "-240px";
      content.style.marginLeft = "0";
      toggleSidebarBtn.innerHTML = '<i class="bi bi-list"></i>';
      sidebar.classList.add("collapsed");
    } else {
      sidebar.style.marginLeft = "0";
      content.style.marginLeft = "240px";
      toggleSidebarBtn.innerHTML = '<i class="bi bi-x"></i>';
      sidebar.classList.remove("collapsed");
    }
  };

  // initialize from saved state (if you want persistence)
  const savedCollapsed = localStorage.getItem("sidebar_collapsed");
  setCollapsed(savedCollapsed === "true");

  toggleSidebarBtn.addEventListener("click", function () {
    setCollapsed(!collapsed);
    localStorage.setItem("sidebar_collapsed", collapsed ? "true" : "false");
  });

  // Optional: allow clicking content to close sidebar on small screens
  content.addEventListener("click", function (e) {
    if (window.innerWidth < 900 && !collapsed) {
      // collapse automatically on mobile when user taps content
      setCollapsed(true);
      localStorage.setItem("sidebar_collapsed", "true");
    }
  });

  // Make sure keyboard accessibility (press 'm' to toggle)
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "m" || ev.key === "M") {
      setCollapsed(!collapsed);
      localStorage.setItem("sidebar_collapsed", collapsed ? "true" : "false");
    }
  });
});
