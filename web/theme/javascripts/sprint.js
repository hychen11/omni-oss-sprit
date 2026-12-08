// 「今天」：按访问者的本地日期
//   - 逐日计划页：给当天的日期标题加 .mls-today（标题 id 就是 YYYY-MM-DD）
//   - 首页 / 计划总览：把「今天的计划」按钮指到当天，给本周的卡片描边，首页显示「第 N 天」
// 调试或截图时可以用 ?today=2026-12-09 指定日期。
// navigation.instant 下每次切页都会触发 document$，所以每页重新跑一次。
document$.subscribe(({ body }) => {
  const pad = (n) => String(n).padStart(2, "0");
  const now = new Date();
  const forced = new URLSearchParams(location.search).get("today");
  const today = /^\d{4}-\d{2}-\d{2}$/.test(forced || "")
    ? forced
    : `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;

  const day = document.getElementById(today);
  if (day && day.classList.contains("mls-day")) day.classList.add("mls-today");

  body.querySelectorAll("a.mls-week").forEach((a) => {
    a.classList.toggle("mls-current", a.dataset.first <= today && today <= a.dataset.last);
  });

  const data = body.querySelector("script.mls-plan-dates");
  if (!data) return;
  const dates = JSON.parse(data.textContent);
  const keys = Object.keys(dates).sort();
  const base = JSON.parse(document.getElementById("__config").textContent).base;
  const url = (p) => new URL(`${base}/${p}`, location.href).href;

  const btn = body.querySelector(".mls-today-btn");
  if (btn) {
    if (dates[today]) {
      btn.href = url(dates[today]);
    } else if (keys.length && today < keys[0]) {
      btn.href = url(dates[keys[0]]);
      btn.textContent = "第一天的计划";
    } else {
      btn.remove();   // 冲刺结束后不再有「今天」
    }
  }

  const stat = body.querySelector(".mls-stat--today");
  if (stat && dates[today]) {
    const n = Math.round((Date.parse(today) - Date.parse(keys[0])) / 864e5) + 1;
    const wd = "日一二三四五六"[new Date(`${today}T00:00:00`).getDay()];
    stat.lastElementChild.textContent = `第 ${n} 天 / 共 ${keys.length} 天 · ${today.slice(5).replace("-", "/")} 周${wd}`;
    stat.hidden = false;
  }
});
