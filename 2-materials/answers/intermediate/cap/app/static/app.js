// 画面の動き：ログイン・登録・予約・一覧・取り消し
import { authHeaders, errorText, reservationText, slotOptions } from "./view.js";

const message = document.querySelector("#message");
const loginArea = document.querySelector("#login-area");
const reserveArea = document.querySelector("#reserve-area");
const list = document.querySelector("#reservation-list");

// トークンは、タブを閉じると消える sessionStorage に置く
let token = sessionStorage.getItem("token");

function show(text) {
  message.textContent = text;
}

async function call(path, options = {}) {
  const res = await fetch(path, { ...options, headers: authHeaders(token) });
  if (res.status === 401) {
    logout();
  }
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(errorText(res.status, body));
  }
  return res.status === 204 ? null : res.json();
}

function credentials() {
  const form = new FormData(document.querySelector("#login-form"));
  return JSON.stringify({ email: form.get("email"), password: form.get("password") });
}

async function login() {
  const data = await call("/login", { method: "POST", body: credentials() });
  token = data.token;
  sessionStorage.setItem("token", token);
  render();
}

function logout() {
  token = null;
  sessionStorage.removeItem("token");
  render();
}

async function loadReservations() {
  const items = await call("/reservations");
  list.replaceChildren();
  for (const r of items) {
    const li = document.createElement("li");
    const text = document.createElement("span");
    text.textContent = reservationText(r);
    const cancel = document.createElement("button");
    cancel.type = "button";
    cancel.textContent = "取り消す";
    cancel.addEventListener("click", () => run(async () => {
      await call(`/reservations/${r.id}`, { method: "DELETE" });
      show("取り消しました");
      await loadReservations();
    }));
    li.append(text, cancel);
    list.append(li);
  }
}

function render() {
  loginArea.hidden = Boolean(token);
  reserveArea.hidden = !token;
  if (token) run(loadReservations);
}

async function run(action) {
  try {
    await action();
  } catch (error) {
    show(error.message);
  }
}

document.querySelector("#time-select").append(...slotOptions().map((t) => new Option(t, t)));

document.querySelector("#login-form").addEventListener("submit", (event) => {
  event.preventDefault();
  run(async () => {
    await login();
    show("ログインしました");
  });
});

document.querySelector("#signup-button").addEventListener("click", () => run(async () => {
  await call("/signup", { method: "POST", body: credentials() });
  await login();
  show("登録しました");
}));

document.querySelector("#reserve-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const form = new FormData(event.target);
  run(async () => {
    await call("/reservations", {
      method: "POST",
      body: JSON.stringify({ date: form.get("date"), time: form.get("time"), people: Number(form.get("people")) }),
    });
    show("予約しました");
    await loadReservations();
  });
});

document.querySelector("#logout-button").addEventListener("click", logout);

render();
