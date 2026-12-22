// 画面に出す文や、送るデータを作る関数（画面の部品には触らない。Node.js でも試せる）

export function slotOptions() {
  const slots = [];
  for (let minutes = 10 * 60; minutes <= 19 * 60 + 30; minutes += 30) {
    const h = String(Math.floor(minutes / 60)).padStart(2, "0");
    const m = String(minutes % 60).padStart(2, "0");
    slots.push(`${h}:${m}`);
  }
  return slots;
}

export function reservationText(r) {
  const [, month, day] = r.date.split("-").map(Number);
  return `${month}月${day}日 ${r.time} ${r.people}名`;
}

export function authHeaders(token) {
  return { "Content-Type": "application/json", Authorization: `Bearer ${token}` };
}

export function errorText(status, body) {
  if (status === 401) return "ログインしてください";
  if (status === 404) return "予約が見つかりません";
  if (status === 409) return body && typeof body.detail === "string" ? body.detail : "予約できませんでした";
  if (status === 422) return "入力を確かめてください";
  return "エラーが起きました。時間をおいて試してください";
}
