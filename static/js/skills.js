function initSkills(root) {
  const editor = root.querySelector(".skill-editor");
  if (!editor) return;
  const stored = editor.querySelector("[name=skill_names]");
  const skills = new Set(stored.value.split(",").map(value => value.trim()).filter(Boolean));
  const chips = document.createElement("ul");
  chips.className = "skill-chips";
  const input = document.createElement("input");
  input.id = "new-skill";
  input.maxLength = Number(stored.dataset.skillMaxLength);
  input.setAttribute("list", "known-skills");
  input.dataset.skillSearch = "";
  const label = editor.querySelector("label");
  label.htmlFor = input.id;
  label.textContent = "Технология";
  const add = document.createElement("button");
  add.type = "button";
  add.className = "black-button";
  add.textContent = "Добавить";
  stored.type = "hidden";
  editor.append(input, add, chips);

  function render() {
    chips.replaceChildren();
    for (const name of skills) {
      const item = document.createElement("li");
      const remove = document.createElement("button");
      remove.type = "button";
      remove.textContent = "×";
      remove.setAttribute("aria-label", "Удалить " + name);
      remove.onclick = () => { skills.delete(name); render(); input.focus(); };
      item.append(name, remove);
      chips.append(item);
    }
    stored.value = [...skills].join(", ");
  }
  function commit() {
    for (const name of input.value.split(",").map(value => value.trim()).filter(Boolean)) {
      if (![...skills].some(skill => skill.toLowerCase() === name.toLowerCase())) skills.add(name);
    }
    input.value = "";
    render();
  }
  add.onclick = () => { commit(); input.focus(); };
  input.addEventListener("keydown", event => {
    if (event.key === "Enter") { event.preventDefault(); commit(); }
  });
  editor.closest("form").addEventListener("submit", commit);
  render();
}

initSkills(document);
