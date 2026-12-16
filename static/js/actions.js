document.addEventListener("submit", async event => {
  const form = event.target.closest("form[data-action]");
  if (!form) return;
  event.preventDefault();
  const button = form.querySelector("button");
  if (button.disabled) return;
  button.disabled = true;
  try {
    const response = await fetch(form.action, {
      method: "POST",
      body: new FormData(form),
    });
    if (response.redirected) {
      location.assign(response.url);
      return;
    }
    if (!response.ok) {
      toast("Не удалось выполнить действие. Обновите страницу.", {type: "error"});
      return;
    }
    if (form.dataset.action !== "favorite" || document.body.dataset.page === "favorites") {
      location.reload();
      return;
    }
    const {favorited} = await response.json();
    button.classList.toggle("favorite", favorited);
    button.classList.toggle("not-favorite", !favorited);
    button.setAttribute("aria-pressed", String(favorited));
    button.setAttribute("aria-label", favorited ? "Убрать из избранного" : "Добавить в избранное");
  } catch {
    toast("Проверьте соединение и обновите страницу.", {type: "error"});
  } finally {
    button.disabled = false;
  }
});
