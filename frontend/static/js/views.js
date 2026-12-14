export const escape = value => String(value ?? "").replace(/[&<>"']/g, char =>
  ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[char]);

export function external(value) {
  try {
    const url = new URL(value);
    return /^(https?:)$/.test(url.protocol) ? escape(url.href) : "";
  } catch {
    return "";
  }
}

export const profileUrl = person => "/users/" + person.id + "/";
export const projectUrl = project => "/projects/" + project.id;
export const fullName = person => escape(person.surname + " " + person.name);
export const avatar = person => `<img class="avatar" src="${escape(person.avatar || "/static/images/default-avatar.png")}" alt="">`;
export const link = (href, label) => `<a class="black-button" href="${escape(href)}">${label}</a>`;
export const button = (label, path, method, data) => `<form data-action="${path}" data-method="${method}"${data ? " data-payload='" + escape(JSON.stringify(data)) + "'" : ""}>
  <button class="black-button">${label}</button><p class="form-error" role="alert" hidden></p>
</form>`;
export const share = label => `<button type="button" class="icon-action share-button" title="${label}" aria-label="${label}">
  <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2v13m4-9-4-4-4 4M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/></svg>
</button>`;

export function favorite(project) {
  const saved = project.is_favorite;
  const label = saved ? "Убрать из избранного" : "Добавить в избранное";
  return `<form data-action="/projects/${project.id}/toggle-favorite/" data-method="POST">
    <button class="icon-action ${saved ? "favorite" : "not-favorite"}" title="${label}" aria-label="${label}">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21 3.5 12.5A5.7 5.7 0 0 1 12 5a5.7 5.7 0 0 1 8.5 7.5Z"/></svg>
    </button><p class="form-error" role="alert" hidden></p>
  </form>`;
}
export const tags = skills => `<ul class="skill-chips">${skills.map(skill => `<li>${escape(skill.name)}</li>`).join("")}</ul>`;
const dateFormat = new Intl.DateTimeFormat("ru-RU", { timeZone: "Europe/Moscow" });
export const date = value => dateFormat.format(new Date(value));

export function card(project, user) {
  return `<article class="project-card">
    <a class="person-link" href="${profileUrl(project.owner)}">${avatar(project.owner)} ${fullName(project.owner)}</a>
    <h3><a href="${projectUrl(project)}">${escape(project.name)}</a></h3>
    <p>${escape(project.description.length > 150 ? project.description.slice(0, 147) + "…" : project.description)}</p>
    <footer class="project-card-footer"><span>${date(project.created_at)} · ${project.status === "open" ? "Открыт" : "Закрыт"}</span>
      ${user ? favorite(project) : ""}
    </footer>
  </article>`;
}

export function pageUrl(url) {
  const query = new URL(location.href).searchParams;
  const page = new URL(url, location.origin).searchParams.get("page");
  if (page && page !== "1") query.set("page", page);
  else query.delete("page");
  return location.pathname + (query.size ? "?" + query : "");
}

export function pagination(data) {
  const pageLink = (url, name) => url ? link(pageUrl(url), name) : "";
  return `<nav class="page-links" aria-label="Страницы">${pageLink(data.previous, "Назад")}${pageLink(data.next, "Далее")}</nav>`;
}

export function input(label, name, value = "", options = "") {
  return `<label>${label}<input name="${name}" value="${escape(value)}" ${options}></label>`;
}

export function form(action, method, content, label, mode = "") {
  return `<form class="editor" data-action="${action}" data-method="${method}" data-mode="${mode}">
    ${content}<p class="form-error" role="alert" hidden></p><button class="black-button">${label}</button>
  </form>`;
}

export function skillEditor(path, skills = []) {
  return `<section class="skill-panel"><h2>Навыки</h2>
    <div class="inline-actions">${skills.map(skill => button("× " + escape(skill.name), path + skill.id + "/", "DELETE")).join("")}</div>
    ${form(path, "POST", input("Новый навык", "name", "", 'required maxlength="100" list="suggested-skills" data-skill-search') +
      '<datalist id="suggested-skills"></datalist>', "Добавить навык")}
  </section>`;
}
