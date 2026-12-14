import { api, isSignedIn, signInWithPassword, signOut } from "./api.js";
import { initSkills } from "./skills.js";
import {
  avatar, button, card, date, escape, external, favorite, form, fullName, input, link,
  pageUrl, pagination, profileUrl, projectUrl, share, skillEditor, tags,
} from "./views.js";

const app = document.querySelector("#app");
const path = location.pathname.replace(/\/$/, "") || "/";
const query = new URLSearchParams(location.search);
const queryString = query.size ? "?" + query : "";
let user;
let returnAfterRemoval;

const filters = {
  "owners-of-favorite-projects": "Авторы избранных проектов",
  "owners-of-participating-projects": "Авторы проектов, в которых я участвую",
  "interested-in-my-projects": "Пользователи, которым нравятся мои проекты",
  "participants-of-my-projects": "Участники моих проектов",
};

function signIn() {
  const next = encodeURIComponent(location.pathname + location.search);
  location.replace("/users/login/?next=" + next);
}

function header() {
  document.querySelector("#site-header").innerHTML = `<div class="app-nav">
    <a class="logo-link" href="/">TeamFinder</a>
    <nav><a href="/project/list/">Проекты</a><a href="/users/list/">Участники</a>
    ${user ? '<a href="/projects/favorites/">Избранное</a>' : ""}</nav>
    ${user ? `<details class="account-menu"><summary>${avatar(user)} ${fullName(user)}</summary>
      <a href="${profileUrl(user)}">Мой профиль</a><a href="/users/edit-profile/">Редактировать профиль</a>
      <a href="/users/change-password/">Сменить пароль</a>${user.can_admin ? '<a href="/admin/">Администрирование</a>' : ""}
      <button class="black-button" type="button" data-sign-out>Выйти</button></details>` :
      `<nav><a href="/users/login/">Войти</a>${link("/users/register/", "Регистрация")}</nav>`}
  </div>`;
}

function fieldFilters(options = "") {
  return `<form method="get" class="filter-form">${options}
    ${input("Навык", "skill", query.get("skill"), 'list="suggested-skills" data-skill-search')}
    <datalist id="suggested-skills"></datalist><button class="black-button">Применить</button>
    ${query.has("filter") || query.has("skill") ? `<a href="${escape(path)}">Сбросить</a>` : ""}</form>`;
}

async function listProjects(isFavorites) {
  const endpoint = isFavorites ? "/me/favorites/" : "/projects/";
  const data = await api(endpoint + queryString);
  returnAfterRemoval = isFavorites && data.previous && !data.next && data.results.length === 1
    ? pageUrl(data.previous) : null;
  return `<div class="project-header"><h1>${isFavorites ? "Избранное" : "Все проекты"}</h1>
    ${user && !isFavorites ? link("/projects/create-project", "Создать проект") : ""}</div>
    ${isFavorites ? "" : fieldFilters()}
    <div class="projects-grid">${data.results.map(project => card(project, user)).join("") || "<p>Пока нет проектов.</p>"}</div>
    ${pagination(data)}`;
}

async function directory() {
  const data = await api("/users/" + queryString);
  const options = Object.entries(filters).map(([key, title]) =>
    `<option value="${key}"${query.get("filter") === key ? " selected" : ""}>${title}</option>`).join("");
  return `<h1>Участники</h1>${fieldFilters(user ? '<label>Пользователи<select name="filter"><option value="">Все</option>' + options + "</select></label>" : "")}
    <div class="participants-grid">${data.results.map(person => `<article class="participant-card">
      <a href="${profileUrl(person)}">${avatar(person)} <strong>${fullName(person)}</strong></a>
      <p>${escape(person.about.slice(0, 80))}</p>
      <details><summary>Посмотреть контакты</summary>
        <a href="mailto:${escape(person.email)}">${escape(person.email)}</a>
        ${person.phone ? `<a href="tel:${escape(person.phone)}">${escape(person.phone)}</a>` : ""}
        ${external(person.github_url) ? `<a href="${external(person.github_url)}">GitHub</a>` : ""}
      </details>
    </article>`).join("") || "<p>Участники не найдены.</p>"}</div>${pagination(data)}`;
}

async function profile(id) {
  const person = await api(`/users/${id}/`);
  const mine = user?.id === person.id;
  const github = external(person.github_url);
  return `<article class="detail"><div class="person-heading">${avatar(person)}<h1>${fullName(person)}</h1></div>
    <p class="multiline">${escape(person.about)}</p><p>${escape(person.email)} ${escape(person.phone)}</p>
    ${github ? `<a href="${github}">GitHub</a>` : ""}<div class="inline-actions">
    ${mine ? link("/users/edit-profile/", "Редактировать профиль") + link("/projects/create-project", "Добавить проект") : ""}
    ${mine ? share("Поделиться профилем") : ""}</div>
    <h2>Навыки</h2>${tags(person.skills) || ""}</article>
    <h2>Проекты</h2><div class="projects-grid">${person.owned_projects.map(project => card(project, user)).join("") || "<p>Пока нет проектов.</p>"}</div>`;
}

async function detail(id) {
  const project = await api(`/projects/${id}/`);
  const owner = user?.id === project.owner.id;
  const canEdit = owner || user?.can_edit_projects;
  const open = project.status === "open";
  const member = project.is_participant;
  const github = external(project.github_url);
  return `<article class="detail">
    <a class="person-link" href="${profileUrl(project.owner)}">${avatar(project.owner)} ${fullName(project.owner)}</a>
    <h1>${escape(project.name)}</h1><p>${date(project.created_at)} · ${open ? "Открыт" : "Закрыт"}</p>
    <p class="multiline">${escape(project.description)}</p>${github ? `<a href="${github}">Репозиторий на GitHub</a>` : ""}
    <div class="inline-actions">
      ${share("Поделиться ссылкой на проект")}
      ${user ? favorite(project) : link("/users/login/?next=" + encodeURIComponent(projectUrl(project)), "Войти для добавления в избранное")}
      ${canEdit ? link(projectUrl(project) + "/edit", "Редактировать проект") : ""}
      ${owner && open ? button("Завершить проект", `/projects/${id}/complete/`, "POST") : ""}
      ${user && !owner && (open || member) ? button(member ? "Отказаться от участия" : "Участвовать", `/projects/${id}/toggle-participate/`, "POST") : ""}
    </div>
    <h2>Необходимые навыки</h2>${owner ? skillEditor(`/projects/${id}/skills/`, project.skills) : tags(project.skills)}
    ${owner ? `<h2>Участники проекта (${project.participants_count})</h2>
    <ul class="people-list">${project.participants.map(person => `<li><a class="person-link" href="${profileUrl(person)}">${avatar(person)} ${fullName(person)}</a></li>`).join("")}</ul>` : ""}
  </article>`;
}

function accountForm(type) {
  if (type === "edit-profile") {
    const skillNames = user.skills.map(skill => skill.name).join(", ");
    const fields = input("Имя", "name", user.name, 'required maxlength="124"') +
      input("Фамилия", "surname", user.surname, 'required maxlength="124"') +
      input("Электронная почта", "email", user.email, 'type="email" required') +
      input("Телефон", "phone", user.phone, 'type="tel" maxlength="12"') +
      input("GitHub", "github_url", user.github_url, 'type="url"') +
      `<label>О себе<textarea name="about" maxlength="256">${escape(user.about)}</textarea></label>
       <label>Аватар<input name="avatar" type="file" accept="image/*"></label>
       <fieldset class="skill-editor"><legend>Навыки</legend><label for="profile-skills">Технологии через запятую</label>
       <input id="profile-skills" name="skill_names" value="${escape(skillNames)}"><datalist id="known-skills"></datalist></fieldset>`;
    return `<h1>Редактирование профиля</h1>${avatar(user)}${form("/me/", "PATCH", fields, "Сохранить", "profile")}`;
  }
  if (type === "change-password") {
    const fields = input("Текущий пароль", "old_password", "", 'type="password" required autocomplete="current-password"') +
      input("Новый пароль", "new_password", "", 'type="password" required autocomplete="new-password"') +
      input("Подтверждение пароля", "confirmation", "", 'type="password" required autocomplete="new-password"');
    return "<h1>Смена пароля</h1>" + form("/me/password/", "POST", fields, "Сменить пароль", "password");
  }
  const register = type === "register";
  const names = register ? input("Имя", "name", "", 'required maxlength="124"') + input("Фамилия", "surname", "", 'required maxlength="124"') : "";
  const fields = names + input("Электронная почта", "email", "", 'type="email" required autocomplete="username"') +
    input("Пароль", "password", "", `type="password" required autocomplete="${register ? "new-password" : "current-password"}"`);
  return `<h1>${register ? "Регистрация" : "Вход"}</h1>
    ${form(register ? "/register/" : "/token/", "POST", fields, register ? "Зарегистрироваться" : "Войти", type)}
    <p><a href="/users/${register ? "login" : "register"}/">${register ? "Войти в аккаунт" : "Создать аккаунт"}</a></p>`;
}

async function projectForm(id) {
  const project = id ? await api(`/projects/${id}/`) : {};
  if (id && project.owner.id !== user.id && !user.can_edit_projects) throw new Error("Редактировать проект может его автор.");
  const fields = input("Название", "name", project.name, 'maxlength="200" required') +
    `<label>Описание<textarea name="description" rows="6">${escape(project.description)}</textarea></label>` +
    input("GitHub", "github_url", project.github_url, 'type="url"') +
    `<label>Статус<select name="status"><option value="open">Открыт</option>
      <option value="closed"${project.status === "closed" ? " selected" : ""}>Закрыт</option></select></label>`;
  return `<h1>${id ? "Редактирование проекта" : "Новый проект"}</h1>` +
    form(id ? `/projects/${id}/` : "/projects/", id ? "PATCH" : "POST", fields, id ? "Сохранить изменения" : "Опубликовать", "project");
}

async function render() {
  try {
    user = null;
    if (isSignedIn()) {
      try {
        user = await api("/me/");
      } catch (error) {
        if (error.status !== 401) throw error;
        signOut();
      }
    }
    header();
    const account = path.match(/^\/users\/(login|register|edit-profile|change-password)$/);
    const person = path.match(/^\/users\/(\d+)$/);
    const project = path.match(/^\/projects\/(\d+)(\/edit)?$/);
    const editing = path === "/projects/create-project" || project?.[2];
    const favorites = path === "/projects/favorites";
    if (!user && (editing || favorites || ["edit-profile", "change-password"].includes(account?.[1]))) return signIn();
    if (account) app.innerHTML = accountForm(account[1]);
    else if (person) app.innerHTML = await profile(person[1]);
    else if (path === "/users/list") app.innerHTML = await directory();
    else if (editing) app.innerHTML = await projectForm(project?.[1]);
    else if (project) app.innerHTML = await detail(project[1]);
    else if (favorites || path === "/project/list" || path === "/projects/list") app.innerHTML = await listProjects(favorites);
    else throw new Error("Страница не найдена.");
    initSkills(app);
  } catch (error) {
    app.innerHTML = `<h1>${error.status === 404 ? "Страница не найдена" : "Не удалось открыть страницу"}</h1>
      <p role="alert">${escape(error.message)}</p>${link("/", "К проектам")}`;
  }
}

document.addEventListener("submit", async event => {
  const formElement = event.target;
  const { action, method, mode, payload } = formElement.dataset;
  if (!action) return;
  event.preventDefault();
  const submitter = event.submitter || formElement.querySelector("button");
  const error = formElement.querySelector(".form-error");
  submitter.disabled = true;
  error.hidden = true;
  try {
    const fields = new FormData(formElement);
    let data = payload ? JSON.parse(payload) : Object.fromEntries(fields);
    if (method === "DELETE") data = undefined;
    if (mode === "profile") {
      const skills = data.skill_names.split(",").map(skill => skill.trim()).filter(Boolean);
      fields.delete("skill_names");
      for (const skill of skills.length ? skills : [""]) fields.append("skills", skill);
      if (!data.avatar.size) fields.delete("avatar");
      if (!fields.get("phone") && !user.phone) fields.delete("phone");
      data = fields;
    }
    if (mode === "password") {
      if (data.new_password !== data.confirmation) throw new Error("Пароли не совпадают.");
      delete data.confirmation;
    }
    const result = mode === "login"
      ? await signInWithPassword(data)
      : await api(action, { method, data });
    if (mode === "register") location.assign("/users/login/");
    else if (mode === "login") {
      const next = query.get("next");
      location.assign(next?.startsWith("/") && new URL(next, location.origin).origin === location.origin ? next : "/");
    } else if (mode === "project") location.assign(projectUrl(result));
    else if (mode === "profile") location.assign(profileUrl(user));
    else if (mode === "password") {
      signOut();
      location.assign("/users/login/");
    }
    else if (returnAfterRemoval && result?.favorited === false) {
      location.replace(returnAfterRemoval);
    } else await render();
  } catch (failure) {
    error.textContent = failure.message;
    error.hidden = false;
  } finally {
    submitter.disabled = false;
  }
});

document.addEventListener("click", event => {
  if (!event.target.closest("[data-sign-out]")) return;
  signOut();
  location.assign("/");
});

let suggestionTimer;
document.addEventListener("input", event => {
  const input = event.target;
  if (!input.matches("[data-skill-search]")) return;
  clearTimeout(suggestionTimer);
  const value = input.value;
  suggestionTimer = setTimeout(async () => {
    try {
      const skills = await api("/skills/?q=" + encodeURIComponent(value));
      if (!input.isConnected || input.value !== value) return;
      const options = skills.map(skill => new Option(skill.name, skill.name));
      input.list.replaceChildren(...options);
    } catch {
      input.list?.replaceChildren();
    }
  }, 200);
});

render();
