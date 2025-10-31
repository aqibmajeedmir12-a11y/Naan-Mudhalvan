document.addEventListener("DOMContentLoaded", function () {
  const sidebar = document.getElementById("sidebar");
  const content = document.getElementById("content");
  const toggleSidebarBtn = document.getElementById("toggleSidebar");
  const themeToggle = document.getElementById("themeToggle");
  const body = document.getElementById("appBody");

  // Sidebar Toggle
  toggleSidebarBtn.addEventListener("click", function () {
    if (sidebar.style.marginLeft === "-240px") {
      sidebar.style.marginLeft = "0";
      content.style.marginLeft = "240px";
      toggleSidebarBtn.innerHTML = `<i class="bi bi-x"></i>`;
    } else {
      sidebar.style.marginLeft = "-240px";
      content.style.marginLeft = "0";
      toggleSidebarBtn.innerHTML = `<i class="bi bi-list"></i>`;
    }
  });

  // Dark/Light Theme Toggle
  const savedTheme = localStorage.getItem("theme");
  if (savedTheme === "light") {
    body.classList.remove("dark-mode");
  }

  themeToggle.addEventListener("click", () => {
    body.classList.toggle("dark-mode");
    const mode = body.classList.contains("dark-mode") ? "dark" : "light";
    localStorage.setItem("theme", mode);
    themeToggle.innerHTML = mode === "dark"
      ? '<i class="bi bi-moon-stars"></i>'
      : '<i class="bi bi-brightness-high"></i>';
  });
});
