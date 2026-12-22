// 画面に出す文字や、送るデータを作る関数（画面の部品に触らないので、テストしやすい）

/** 予約1件を「佐藤さん 1月15日 18:30 4名」の形の文字にする。 */
export function reservationText(r) {
  const [, month, day] = r.day.split("-").map(Number);
  return `${r.name}さん ${month}月${day}日 ${r.start.slice(0, 5)} ${r.party}名`;
}

/** フォームの値（すべて文字列）を、APIに送るデータにする。人数は数にする。 */
export function toPayload(values) {
  return { name: values.name.trim(), day: values.day, start: values.start, party: Number(values.party) };
}

/** APIのエラーの返事から、お客さまに見せる文を作る。 */
export function errorText(status, body) {
  if (status === 422) {
    return "入力を確かめてください（" + body.detail.map((d) => d.loc.at(-1)).join("、") + "）";
  }
  if (status === 409) {
    return body.detail;
  }
  return "予約できませんでした。時間をおいて、もう一度お試しください";
}
