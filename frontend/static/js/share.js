document.addEventListener("click", async event => {
  const button = event.target.closest(".share-button");
  if (!button) return;
  event.preventDefault();
  const url = new URL(button.dataset.url || location.href, location.origin).href;
  document.querySelector(".share-notice")?.remove();
  const notice = document.createElement("aside");
  notice.className = "share-notice";
  notice.setAttribute("role", "status");
  document.body.append(notice);
  const safari = /^((?!chrome|android|crios|fxios).)*safari/i.test(navigator.userAgent);
  if (!safari && navigator.clipboard) {
    try {
      await navigator.clipboard.writeText(url);
      notice.textContent = "Ссылка скопирована";
      setTimeout(() => notice.remove(), 2200);
      return;
    } catch { /* Show the selectable link when clipboard access is unavailable. */ }
  }
  const input = document.createElement("input");
  input.readOnly = true;
  input.value = url;
  input.setAttribute("aria-label", "Ссылка для копирования");
  const close = document.createElement("button");
  close.type = "button";
  close.textContent = "Закрыть";
  close.onclick = () => notice.remove();
  notice.append(input, close);
  input.focus();
  input.select();
});
