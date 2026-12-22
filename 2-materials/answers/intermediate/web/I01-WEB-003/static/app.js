// 画面の動き：一覧を取り出して表示し、フォームから予約を送る
import { errorText, reservationText, toPayload } from "./view.js";

const form = document.querySelector("#reserve-form");
const list = document.querySelector("#reservation-list");
const message = document.querySelector("#message");

async function loadReservations() {
  const response = await fetch("/api/reservations");
  const reservations = await response.json();
  list.replaceChildren();
  for (const r of reservations) {
    const li = document.createElement("li");
    li.textContent = reservationText(r); // textContent なら、名前にタグが入っていても文字として出る
    list.append(li);
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault(); // ページの再読み込みを止める
  const values = Object.fromEntries(new FormData(form));
  const response = await fetch("/api/reservations", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(toPayload(values)),
  });
  if (response.ok) {
    message.textContent = "予約しました";
    form.reset();
    await loadReservations();
  } else {
    message.textContent = errorText(response.status, await response.json());
  }
});

loadReservations();
