const $ = (s) => document.querySelector(s);
const KEY = "subs.token";
const form = $("#form");
let mode = "login";
let token = localStorage.getItem(KEY);

async function api(path, options = {}) {
  const headers = { "Content-Type": "application/json", "X-Timezone": Intl.DateTimeFormat().resolvedOptions().timeZone };
  if (token) headers.Authorization = `Bearer ${token}`;
  let response;
  try {
    response = await fetch(`/api/v1${path}`, { ...options, headers });
  } catch {
    throw new Error("Нет связи с сервером. Проверьте интернет и повторите.");
  }
  const data = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    const text = typeof data?.detail === "string" ? data.detail : "Не получилось. Проверьте данные и повторите.";
    throw Object.assign(new Error(text), { status: response.status });
  }
  return data;
}

function setMode(next) {
  mode = next;
  const register = mode === "register";
  for (const b of document.querySelectorAll("[data-mode]")) b.setAttribute("aria-pressed", b.dataset.mode === mode);
  $("#repeat").hidden = !register;
  form.elements.repeat.required = register;
  form.elements.password.autocomplete = register ? "new-password" : "current-password";
  $("#submit").textContent = register ? "Зарегистрироваться" : "Войти";
  $("#error").textContent = "";
}

function showAuth(message = "") {
  $("#home").hidden = true;
  $("#edit").close();
  $("#view").replaceChildren();
  $("#auth").hidden = false;
  form.reset();
  form.elements.password.type = form.elements.repeat.type = "password";
  setMode("login");
  $("#error").textContent = message;
}

function logout(message) {
  token = null;
  localStorage.removeItem(KEY);
  showAuth(message);
}

const PERIODS = { 1: "Ежемесячно", 3: "Раз в квартал", 12: "Ежегодно" };
const TABS = { home: "Главная", subs: "Подписки", calendar: "Календарь", forecast: "Прогноз" };
let me, tab = "home", month = new Date(), day = null, query = "", sortBy = "next_charge", sortDir = 1, category = "", renderId = 0;

const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const date = (s, o = { day: "numeric", month: "short" }) => new Date(`${s}T12:00`).toLocaleDateString("ru-RU", o);
const money = (v, c = "RUB") => new Intl.NumberFormat("ru-RU", { style: "currency", currency: c }).format(v);
const events = (a, b) => api(`/calendar/events?start=${iso(a)}&end=${iso(b)}`);

function el(tag, props = {}, ...children) {
  const node = Object.assign(document.createElement(tag), props);
  node.append(...children);
  return node;
}
const card = (...c) => el("div", { className: "card" }, ...c);
const title = (t) => el("h2", { textContent: t });
const text = (t) => el("p", { textContent: t });
const button = (t, onclick) => el("button", { type: "button", className: "pill", textContent: t, onclick });
const item = (left, right) => el("div", { className: "item" }, el("span", { textContent: left }), el("span", { textContent: right }));
const eventItem = (e) => item(`${date(e.charged_on)} · ${e.subscription.name}`, money(e.subscription.amount, e.subscription.currency));

const panel = (name, ...c) => el("section", { className: "card" }, title(name), ...c);
const table = (head, rows) => el("div", { className: "scroll" }, el("table", {},
  el("thead", {}, el("tr", {}, ...head.map((h) => el("th", {}, h)))),
  el("tbody", {}, ...rows.map((r) => el("tr", {}, ...r.map((c, i) => {
    const td = el("td", {}, c);
    td.dataset.label = typeof head[i] === "string" ? head[i] : head[i].dataset.label;
    return td;
  }))))));
const eventTable = (list) => table(["Дата", "Название", "Сумма"], list.map((e) =>
  [date(e.charged_on), e.subscription.name, money(e.subscription.amount, e.subscription.currency)]));
const stat = (name, value) => el("div", { className: "stat" }, el("span", { textContent: name }), el("b", { textContent: value }));
const bar = (share) => el("div", { className: "bar", style: `width:${share * 100}%` });

const views = {
  async home() {
    const today = new Date();
    const [subs, forecast, notes, soon, rates] = await Promise.all([
      api("/subscriptions"), api("/calendar/forecast"), api("/calendar/reminders"),
      events(today, new Date(today.getTime() + 399 * 864e5)), api("/rates"),
    ]);
    const member = card(
      el("div", {}, title(me.login), text(`Считает денежки с ${new Date(me.created_at).getFullYear()} года`)),
      el("div", { className: "talk" }, el("img", { src: "/img/panther-cut.png", alt: "Пантера в розовых бигуди" }), el("p", { className: "bubble", textContent: "Я слежу за твоими расходами" })));
    member.classList.add("member");
    const sums = {};
    for (const x of subs) sums[x.category] = (sums[x.category] ?? 0) + x.amount * (rates[x.currency] ?? 1) / x.period_months;
    const max = Math.max(1, ...Object.values(sums));
    return [
      member,
      el("div", { className: "stats" },
        stat("Подписок", subs.length), stat("В этом месяце", money(forecast.months[0].total_rub)),
        stat("За 12 месяцев", money(forecast.total_rub)), stat("Ближайшее", soon[0] ? date(soon[0].charged_on) : "нет")),
      panel("Ближайшие платежи", soon.length ? eventTable(soon.slice(0, 8)) : button("Добавить первую подписку", () => edit())),
      panel("Напоминания", notes.length ? eventTable(notes) : text("Пока ничего срочного.")),
      panel("В месяц по категориям", ...(subs.length ? Object.entries(sums).sort((p, q) => q[1] - p[1])
        .map(([name, v]) => el("div", {}, item(name, money(v)), bar(v / max))) : [text("Появится после первой подписки.")])),
    ];
  },

  async subs() {
    const subs = await api("/subscriptions");
    const list = el("div");
    const draw = () => {
      const found = subs.filter((s) => s.name.toLowerCase().includes(query.toLowerCase()) && (!category || s.category === category));
      found.sort((x, z) => sortDir * (sortBy === "amount" ? x.amount - z.amount : String(x[sortBy]).localeCompare(String(z[sortBy]), "ru")));
      const sorter = (label, key) => {
        const b = el("button", { type: "button", className: "sort", textContent: label + (sortBy === key ? (sortDir > 0 ? " ↑" : " ↓") : ""),
          onclick: () => { sortDir = sortBy === key ? -sortDir : 1; sortBy = key; draw(); } });
        b.dataset.label = label;
        return b;
      };
      list.replaceChildren(table(
        [sorter("Название", "name"), sorter("Сумма", "amount"), sorter("Категория", "category"), "Период", sorter("Списание", "next_charge"), "Действия"],
        found.map((s) => [s.name, money(s.amount, s.currency), s.category, PERIODS[s.period_months], date(s.next_charge),
          el("div", { className: "row" }, button("Изменить", () => edit(s)), button("Удалить", (e) => remove(e.target, s)))])));
      if (!found.length) list.replaceChildren(text("Ничего не найдено."));
    };
    const search = el("input", { type: "search", placeholder: "Поиск по названию", ariaLabel: "Поиск по названию", value: query,
      oninput: (e) => { query = e.target.value; draw(); } });
    const select = el("select", { ariaLabel: "Категория", onchange: (e) => { category = e.target.value; draw(); } },
      el("option", { value: "", textContent: "Все категории" }),
      ...[...$("#subform").elements.category.options].map((o) => el("option", { textContent: o.value })));
    select.value = category;
    draw();
    const csv = () => {
      const cell = (v) => `"${String(v).replace(/^([=+\-@\t\r])/, "'$1").replaceAll('"', '""')}"`;
      const rows = [["Название", "Сумма", "Валюта", "Категория", "Период, мес.", "Следующее списание"],
        ...subs.map((s) => [s.name, s.amount, s.currency, s.category, s.period_months, s.next_charge])];
      const blob = new Blob(["\ufeff" + rows.map((r) => r.map(cell).join(";")).join("\r\n")], { type: "text/csv" });
      el("a", { href: URL.createObjectURL(blob), download: "subscriptions.csv" }).click();
    };
    return [panel("Подписки", el("div", { className: "row" }, search, select, button("Добавить ♡", () => edit()), button("Скачать CSV", csv)), list)];
  },

  async calendar() {
    const y = month.getFullYear(), m = month.getMonth();
    const first = new Date(y, m, 1), last = new Date(y, m + 1, 0);
    const found = await events(first, last);
    const move = (n) => { month = new Date(y, m + n, 1); day = null; render(); };
    const grid = el("div", { className: "cal" }, ..."Пн Вт Ср Чт Пт Сб Вс".split(" ").map((d) => el("b", { textContent: d })));
    for (let i = 0; i < (first.getDay() + 6) % 7; i++) grid.append(el("span"));
    for (let n = 1; n <= last.getDate(); n++) {
      const key = iso(new Date(y, m, n));
      grid.append(el("button", { type: "button", textContent: n, ariaPressed: day === key,
        className: found.some((e) => e.charged_on === key) ? "has" : "",
        onclick: () => { day = day === key ? null : key; render(); } }));
    }
    const shown = found.filter((e) => !day || e.charged_on === day);
    return [
      card(el("div", { className: "row" }, button("Назад", () => move(-1)),
        title(month.toLocaleDateString("ru-RU", { month: "long", year: "numeric" })), button("Вперёд", () => move(1))), grid),
      panel(day ? `Списания ${date(day)}` : "Списания за месяц", shown.length ? eventTable(shown) : text("Списаний нет.")),
    ];
  },

  async forecast() {
    const [data, rates] = await Promise.all([api("/calendar/forecast"), api("/rates")]);
    const max = Math.max(1, ...data.months.map((r) => Number(r.total_rub)));
    const inputs = ["USD", "EUR"].map((code) => el("input", { name: code, type: "number", min: "0.0001", max: "1000000", step: "0.0001", required: true, value: rates[code] }));
    const ratesForm = el("form", { className: "card" }, title("Курсы к рублю"),
      ...inputs.map((i) => el("label", {}, i.name, i)), el("p", { className: "err" }), el("button", { className: "submit", textContent: "Сохранить курсы" }));
    ratesForm.onsubmit = async (event) => {
      event.preventDefault();
      try {
        for (const i of inputs) await api(`/rates/${i.name}`, { method: "PUT", body: JSON.stringify({ rate: i.value }) });
        render();
      } catch (error) { ratesForm.querySelector(".err").textContent = error.message; }
    };
    const chart = el("div", { className: "chart" }, ...data.months.map((r) => el("div", {},
      el("i", { style: `height:${(r.total_rub / max) * 100}%`, title: money(r.total_rub) }),
      el("span", { textContent: date(`${r.month}-01`, { month: "short" }).replace(".", "") }))));
    return [panel(`За 12 месяцев: ${money(data.total_rub)}`, chart),
      panel("По месяцам", table(["Месяц", "Сумма"], data.months.map((r) =>
        [date(`${r.month}-01`, { month: "long", year: "numeric" }), money(r.total_rub)]))),
      ratesForm];
  },
};

async function render() {
  const id = ++renderId;
  $("#view").dataset.tab = tab;
  for (const b of $("nav").children) b.setAttribute("aria-pressed", b.dataset.tab === tab);
  try {
    const nodes = await views[tab]();
    if (id === renderId && token) $("#view").replaceChildren(...nodes);
  } catch (error) {
    if (error.status === 401) logout(error.message);
    else if (id === renderId) $("#view").replaceChildren(text(error.message), button("Повторить", render));
  }
}

let editing = null;
function edit(sub) {
  editing = sub?.id;
  const f = $("#subform");
  f.reset();
  const values = sub ?? { name: "", amount: "", currency: "RUB", category: "Другое", period_months: 1, start: iso(new Date()), last_day: false, remind_days: 3 };
  for (const input of f.elements) {
    if (!(input.name in values)) continue;
    if (input.type === "checkbox") input.checked = values[input.name];
    else input.value = values[input.name];
  }
  $("#edit-title").textContent = sub ? "Изменить подписку" : "Новая подписка";
  f.querySelector(".err").textContent = "";
  $("#edit").showModal();
}

async function remove(target, sub) {
  if (target.textContent !== "Точно удалить?") {
    target.textContent = "Точно удалить?";
    return;
  }
  try {
    await api(`/subscriptions/${sub.id}`, { method: "DELETE" });
    render();
  } catch (error) { target.textContent = error.message; }
}

$("#subform").addEventListener("submit", async (event) => {
  event.preventDefault();
  const f = event.target;
  const body = Object.fromEntries(new FormData(f));
  body.last_day = f.elements.last_day.checked;
  body.period_months = Number(body.period_months);
  body.remind_days = Number(body.remind_days);
  const submit = f.querySelector(".submit");
  submit.disabled = true;
  try {
    await api(editing ? `/subscriptions/${editing}` : "/subscriptions", { method: editing ? "PUT" : "POST", body: JSON.stringify(body) });
    $("#edit").close();
    render();
  } catch (error) { f.querySelector(".err").textContent = error.message; }
  finally { submit.disabled = false; }
});
$("#cancel").onclick = () => $("#edit").close();
for (const [key, label] of Object.entries(TABS)) {
  const b = button(label, () => { tab = key; render(); });
  b.dataset.tab = key;
  $("nav").append(b);
}
const theme = (name) => { document.documentElement.dataset.theme = name; localStorage.setItem("subs.theme", name); };
theme(localStorage.getItem("subs.theme") || "light");
$("#theme").onclick = () => theme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");

async function showHome() {
  try {
    me = await api("/auth/me");
    tab = "home"; query = ""; category = ""; day = null; month = new Date();
    $("#view").replaceChildren();
    $("#auth").hidden = true;
    $("#home").hidden = false;
    await render();
  } catch (error) {
    if (error.status === 401) logout(error.message);
    else showAuth(error.message);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const { login, password, repeat } = form.elements;
  if (mode === "register" && password.value !== repeat.value) {
    $("#error").textContent = "Пароли не совпадают";
    return;
  }
  $("#submit").disabled = true;
  $("#error").textContent = "";
  try {
    const data = await api(`/auth/${mode}`, {
      method: "POST",
      body: JSON.stringify({ login: login.value.trim(), password: password.value }),
    });
    token = data.access_token;
    localStorage.setItem(KEY, token);
    await showHome();
  } catch (error) {
    $("#error").textContent = error.message;
  } finally {
    $("#submit").disabled = false;
  }
});

document.querySelectorAll("[data-mode]").forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));
$("#show").addEventListener("change", (e) => {
  form.elements.password.type = form.elements.repeat.type = e.target.checked ? "text" : "password";
});
$("#logout").addEventListener("click", () => logout());

if (token) showHome();
else showAuth();
