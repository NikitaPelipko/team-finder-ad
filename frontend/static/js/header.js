const menuButton = document.querySelector(".user-menu");
const sidebar = document.getElementById("userSidebar");
const overlay = document.getElementById("sidebarOverlay");

if (menuButton && sidebar) {
  function setOpen(open) {
    sidebar.inert = !open;
    sidebar.classList.toggle("show", open);
    overlay.classList.toggle("show", open);
    menuButton.setAttribute("aria-expanded", String(open));
    if (open) sidebar.querySelector("a").focus();
    else menuButton.focus();
  }
  menuButton.addEventListener("click", () => setOpen(sidebar.inert));
  overlay.addEventListener("click", () => setOpen(false));
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && !sidebar.inert) setOpen(false);
  });
}
