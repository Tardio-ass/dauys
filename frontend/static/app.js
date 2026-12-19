const LANGS = ["ru", "kz", "en"];
let lang = "ru";
let pollsCache = [];
let mode = "simulation";
let statusTimer = null;

const I18N = {
  ru: {
    splash_title: "Тайное\nголосование\nбез веса капитала",
    splash_sub: "1 код = 1 голос · Zcash · Dauys",
    splash_cta: "Приступить к голосованию",
    splash_btn: "Перейти →",
    tagline: "1 человек = 1 голос · тайно · проверяемо · built on Zcash",
    nav_create: "Создать опрос", nav_vote: "Голосовать", nav_results: "Результаты", nav_verify: "Проверка",
    intro_title: "Тайное голосование для Zcash-сообществ",
    intro_text: "Каждый участник получает одноразовый код. Голос — это приватная (shielded) транзакция Zcash. Никто не видит, кто как голосовал, а итог может пересчитать любой.",
    sim_warning: "РЕЖИМ СИМУЛЯЦИИ: на сервере нет ключа CipherPay, реальных платежей нет.",
    create_title: "1. Создать опрос", f_admin: "Админ-токен", f_id: "ID опроса", f_title_ru: "Вопрос (RU)", f_title_kz: "Вопрос (KZ)",
    f_title_en: "Вопрос (EN)", f_options: "Варианты (через запятую)", f_voters: "Число участников", btn_create: "＋ Создать опрос",
    codes_hint: "Коды показываются ОДИН раз. Распечатайте и раздайте случайно. На сервере хранятся только хэши.",
    vote_title: "2. Голосовать", f_poll: "Опрос", f_code: "Ваш код", f_option: "Вариант", btn_vote: "Перейти к оплате голоса",
    pay_hint: "Оплатите голос из любого shielded-кошелька Zcash. Голос засчитается автоматически после подтверждения в сети.",
    pay_open: "Открыть страницу оплаты",
    results_title: "3. Результаты", verify_title: "4. Проверка",
    verify_hint: "Загрузите опубликованный протокол и пересчитайте голоса сами. Проверка «онлайн» дополнительно спрашивает платёжный сервис о каждой транзакции.",
    btn_load: "Загрузить протокол", btn_verify: "Пересчитать", btn_live: "Проверить платежи онлайн", details: "Детали",
    footer: "Dauys · Zcash shielded payments via CipherPay · open-source hackathon prototype",
    no_polls: "Пока нет опросов", votes: "голосов", of_voters: "из", participants: "участников", commitment: "Отпечаток списка кодов (SHA-256):",
    st_pending: "Ждём оплату…", st_detected: "Транзакция найдена, ждём подтверждения…", st_confirmed: "Голос засчитан ✓",
    st_expired: "Счёт истёк. Проголосуйте ещё раз.", st_duplicate_rejected: "Этот код уже голосовал — голос не засчитан.",
    st_late_rejected: "Опрос закрыт — голос не засчитан.", ok: "СОВПАДАЕТ: протокол корректен", fail: "РАСХОЖДЕНИЕ: ",
    net: "Сеть", sim: "СИМУЛЯЦИЯ", live: "LIVE", err_json: "Ошибка JSON: ", closed: "закрыт",
  },
  kz: {
    splash_title: "Капитал салмағынсыз\nқұпия дауыс беру",
    splash_sub: "1 код = 1 дауыс · Zcash · Dauys",
    splash_cta: "Дауыс беруге кірісу",
    splash_btn: "Өту →",
    tagline: "1 адам = 1 дауыс · құпия · тексеруге болады · built on Zcash",
    nav_create: "Сауалнама құру", nav_vote: "Дауыс беру", nav_results: "Нәтижелер", nav_verify: "Тексеру",
    intro_title: "Zcash қауымдастықтарына арналған құпия дауыс беру",
    intro_text: "Әр қатысушы бір реттік код алады. Дауыс — Zcash-тың жасырын (shielded) транзакциясы. Кімнің қалай дауыс бергенін ешкім көрмейді, ал қорытындыны кез келген адам қайта санай алады.",
    sim_warning: "СИМУЛЯЦИЯ РЕЖИМІ: серверде CipherPay кілті жоқ, нақты төлем жоқ.",
    create_title: "1. Сауалнама құру", f_admin: "Әкімші токені", f_id: "Сауалнама ID", f_title_ru: "Сұрақ (RU)", f_title_kz: "Сұрақ (KZ)",
    f_title_en: "Сұрақ (EN)", f_options: "Нұсқалар (үтір арқылы)", f_voters: "Қатысушылар саны", btn_create: "＋ Сауалнама құру",
    codes_hint: "Кодтар тек БІР рет көрсетіледі. Басып шығарып, кездейсоқ таратыңыз. Серверде тек хэштер сақталады.",
    vote_title: "2. Дауыс беру", f_poll: "Сауалнама", f_code: "Сіздің кодыңыз", f_option: "Нұсқа", btn_vote: "Дауысты төлеуге өту",
    pay_hint: "Дауысты кез келген shielded Zcash әмиянынан төлеңіз. Желіде расталғаннан кейін дауыс автоматты түрде есептеледі.",
    pay_open: "Төлем бетін ашу",
    results_title: "3. Нәтижелер", verify_title: "4. Тексеру",
    verify_hint: "Жарияланған хаттаманы жүктеп, дауыстарды өзіңіз қайта санаңыз. Онлайн тексеру әр транзакция туралы төлем сервисінен қосымша сұрайды.",
    btn_load: "Хаттаманы жүктеу", btn_verify: "Қайта санау", btn_live: "Төлемдерді онлайн тексеру", details: "Толығырақ",
    footer: "Dauys · Zcash shielded payments via CipherPay · open-source hackathon prototype",
    no_polls: "Әзірге сауалнама жоқ", votes: "дауыс", of_voters: "/", participants: "қатысушы", commitment: "Кодтар тізімінің ізі (SHA-256):",
    st_pending: "Төлем күтілуде…", st_detected: "Транзакция табылды, растау күтілуде…", st_confirmed: "Дауыс есептелді ✓",
    st_expired: "Шоттың мерзімі өтті. Қайта дауыс беріңіз.", st_duplicate_rejected: "Бұл код бұрын дауыс берген — дауыс есептелмеді.",
    st_late_rejected: "Сауалнама жабылған — дауыс есептелмеді.", ok: "СӘЙКЕС: хаттама дұрыс", fail: "СӘЙКЕССІЗДІК: ",
    net: "Желі", sim: "СИМУЛЯЦИЯ", live: "LIVE", err_json: "JSON қатесі: ", closed: "жабық",
  },
  en: {
    splash_title: "Private voting\nwithout coin weight",
    splash_sub: "1 code = 1 vote · Zcash · Dauys",
    splash_cta: "Proceed to voting",
    splash_btn: "Enter →",
    tagline: "1 person = 1 vote · private · verifiable · built on Zcash",
    nav_create: "Create poll", nav_vote: "Vote", nav_results: "Results", nav_verify: "Verify",
    intro_title: "Private voting for Zcash communities",
    intro_text: "Every member gets a one-time code. A vote is a shielded Zcash transaction. Nobody can see who voted for what, and anyone can recount the result.",
    sim_warning: "SIMULATION MODE: the server has no CipherPay key, no real payments are made.",
    create_title: "1. Create a poll", f_admin: "Admin token", f_id: "Poll ID", f_title_ru: "Question (RU)", f_title_kz: "Question (KZ)",
    f_title_en: "Question (EN)", f_options: "Options (comma-separated)", f_voters: "Number of members", btn_create: "＋ Create poll",
    codes_hint: "Codes are shown ONCE. Print them and hand them out at random. The server keeps only their hashes.",
    vote_title: "2. Vote", f_poll: "Poll", f_code: "Your code", f_option: "Option", btn_vote: "Continue to vote payment",
    pay_hint: "Pay for your vote from any shielded Zcash wallet. It is counted automatically once confirmed on-chain.",
    pay_open: "Open payment page",
    results_title: "3. Results", verify_title: "4. Verify",
    verify_hint: "Load the published protocol and recount the votes yourself. The live check also asks the payment processor about every transaction.",
    btn_load: "Load protocol", btn_verify: "Recount", btn_live: "Check payments live", details: "Details",
    footer: "Dauys · Zcash shielded payments via CipherPay · open-source hackathon prototype",
    no_polls: "No polls yet", votes: "votes", of_voters: "of", participants: "members", commitment: "Voter-list fingerprint (SHA-256):",
    st_pending: "Waiting for payment…", st_detected: "Transaction seen, waiting for confirmation…", st_confirmed: "Vote counted ✓",
    st_expired: "Invoice expired. Please vote again.", st_duplicate_rejected: "This code has already voted — not counted.",
    st_late_rejected: "Poll is closed — not counted.", ok: "MATCH: protocol is consistent", fail: "MISMATCH: ",
    net: "Network", sim: "SIMULATION", live: "LIVE", err_json: "JSON error: ", closed: "closed",
  },
};

const t = (key) => I18N[lang][key] ?? I18N.en[key] ?? key;
const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
  const res = await fetch(path, options);
  let data = null;
  try { data = await res.json(); } catch { data = {}; }
  if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
  return data;
}

function applyI18n() {
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.getAttribute("data-i18n")); });
  document.querySelectorAll(".lang-opt").forEach((btn) => {
    btn.classList.toggle("active", btn.dataset.lang === lang);
  });
  document.documentElement.lang = lang === "kz" ? "kk" : lang;
}

function pollTitle(p) { return (lang === "kz" ? p.title_kz : lang === "en" ? p.title_en : p.title_ru) || p.title_ru; }

async function loadConfig() {
  const cfg = await api("/api/config");
  mode = cfg.mode;
  if ($("modeBadge")) $("modeBadge").textContent = mode === "simulation" ? t("sim") : t("live");
  if ($("networkBadge")) $("networkBadge").textContent = `${t("net")}: ${cfg.network}`;
  if ($("simWarning")) $("simWarning").hidden = mode !== "simulation";
}

function enterApp(route) {
  const splash = $("splashScreen");
  if (!splash || splash.hidden) return;
  splash.classList.add("is-leaving");
  document.body.classList.remove("is-splash");
  if (route) setRoute(route);
  setTimeout(() => { splash.hidden = true; }, 450);
}

function setRoute(route) {
  document.querySelectorAll(".tab").forEach((x) => x.classList.toggle("active", x.dataset.route === route));
  $(`page-${route}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
  if (route === "results") fetchPolls();
}

function fillSelect(sel, items, valueOf, labelOf) {
  const prev = sel.value;
  sel.replaceChildren();
  if (!items.length) {
    const empty = document.createElement("option");
    empty.value = "";
    empty.textContent = "—";
    sel.append(empty);
    sel.disabled = true;
    return;
  }
  sel.disabled = false;
  items.forEach((it) => {
    const o = document.createElement("option");
    o.value = valueOf(it);
    o.textContent = labelOf(it);
    sel.append(o);
  });
  if (prev && items.some((it) => valueOf(it) === prev)) sel.value = prev;
}

async function fetchPolls() {
  const data = await api("/api/polls");
  pollsCache = data.polls || [];
  const label = (p) => `${p.id} — ${pollTitle(p)}${p.status !== "open" ? ` (${t("closed")})` : ""}`;
  fillSelect($("votePollSelect"), pollsCache, (p) => p.id, label);
  fillSelect($("resultsPollSelect"), pollsCache, (p) => p.id, label);
  syncVoteOptions();
  renderResults();
}

function currentPoll(selectId) { return pollsCache.find((p) => p.id === $(selectId).value) || pollsCache[0]; }

function syncVoteOptions() {
  const poll = currentPoll("votePollSelect");
  fillSelect($("voteOptionSelect"), poll?.options || [], (o) => o, (o) => o);
}

function renderResults() {
  const poll = currentPoll("resultsPollSelect");
  const box = $("resultsSummary");
  box.replaceChildren();
  if (!poll) { box.textContent = t("no_polls"); return; }
  const header = document.createElement("div");
  header.className = "summary-header";
  header.textContent = `${pollTitle(poll)} · ${poll.votes} ${t("votes")} ${t("of_voters")} ${poll.voters} ${t("participants")}`;
  box.append(header);
  poll.options.forEach((name) => {
    const row = document.createElement("div");
    row.className = "summary-row";
    const n = poll.tally[name] || 0;
    const a = document.createElement("span"); a.textContent = name;
    const b = document.createElement("span"); b.textContent = `${n} (${poll.votes ? ((100 * n) / poll.votes).toFixed(1) : "0.0"}%)`;
    row.append(a, b);
    box.append(row);
  });
  const hash = document.createElement("div");
  hash.className = "summary-hash";
  hash.textContent = t("commitment");
  const code = document.createElement("code");
  code.textContent = poll.commitment;
  hash.append(code);
  box.append(hash);
}

function showVoteStatus(status) {
  const el = $("voteStatus");
  el.className = `verdict ${status === "confirmed" ? "ok" : ["expired", "duplicate_rejected", "late_rejected"].includes(status) ? "fail" : "ok"}`;
  el.textContent = t(`st_${status}`);
}

function watchBallot(invoiceId) {
  clearInterval(statusTimer);
  const check = async () => {
    try {
      const b = await api(`/api/ballots/${encodeURIComponent(invoiceId)}`);
      showVoteStatus(b.status);
      if (!["pending", "detected"].includes(b.status)) { clearInterval(statusTimer); fetchPolls(); }
    } catch (e) { $("voteOutput").textContent = e.message; }
  };
  check();
  statusTimer = setInterval(check, 5000);
}

$("navTabs")?.addEventListener("click", (e) => { const b = e.target.closest(".tab"); if (b) setRoute(b.dataset.route); });
$("langSwitch")?.addEventListener("click", (e) => {
  const b = e.target.closest(".lang-opt");
  if (!b || b.dataset.lang === lang) return;
  lang = b.dataset.lang;
  applyI18n(); loadConfig(); fetchPolls();
});
$("votePollSelect").addEventListener("change", syncVoteOptions);
$("resultsPollSelect").addEventListener("change", renderResults);

$("createPollForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const body = {
    id: String(fd.get("id")).trim(),
    title_ru: String(fd.get("title_ru")).trim(),
    title_kz: String(fd.get("title_kz")).trim(),
    title_en: String(fd.get("title_en")).trim(),
    options: String(fd.get("options")).split(",").map((s) => s.trim()).filter(Boolean),
    voters: Number(fd.get("voters")),
  };
  try {
    const data = await api("/api/polls", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Admin-Token": String(fd.get("admin")) },
      body: JSON.stringify(body),
    });
    $("codesBox").hidden = false;
    $("codesList").textContent = data.codes.join("\n");
    $("createOutput").textContent = "";
    await fetchPolls();
  } catch (err) { $("createOutput").textContent = err.message; }
});

$("castVoteBtn").addEventListener("click", async () => {
  const pollId = $("votePollSelect").value;
  $("voteOutput").textContent = "";
  try {
    const data = await api(`/api/polls/${encodeURIComponent(pollId)}/vote`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code: $("voteCode").value.trim(), option: $("voteOptionSelect").value }),
    });
    $("payBox").hidden = false;
    $("payLink").href = data.checkout_url;
    if (data.price_zec) $("payLink").textContent = `${t("pay_open")} · ${data.price_zec} ZEC`;
    watchBallot(data.invoice_id);
  } catch (err) { $("voteOutput").textContent = err.message; }
});

$("loadProtocolBtn").addEventListener("click", async () => {
  const poll = currentPoll("resultsPollSelect");
  if (!poll) return;
  const proto = await api(`/api/polls/${encodeURIComponent(poll.id)}/protocol`);
  $("verifyPayload").value = JSON.stringify(proto, null, 2);
});

function showVerdict(data) {
  const v = $("verifyVerdict");
  v.className = `verdict ${data.valid ? "ok" : "fail"}`;
  v.textContent = data.valid ? t("ok") : t("fail") + data.reason + (data.all_payments_confirmed === false ? " (payments)" : "");
  $("verifyOutput").textContent = JSON.stringify(data, null, 2);
}

$("runVerifyBtn").addEventListener("click", async () => {
  try {
    const payload = JSON.parse($("verifyPayload").value);
    showVerdict(await api("/api/verify", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) }));
  } catch (err) {
    $("verifyVerdict").className = "verdict fail";
    $("verifyVerdict").textContent = t("err_json") + err.message;
  }
});

$("runLiveBtn").addEventListener("click", async () => {
  const poll = currentPoll("resultsPollSelect");
  if (!poll) return;
  try { showVerdict(await api(`/api/polls/${encodeURIComponent(poll.id)}/verify-live`)); }
  catch (err) { $("verifyVerdict").className = "verdict fail"; $("verifyVerdict").textContent = err.message; }
});

$("enterAppBtn")?.addEventListener("click", () => enterApp());

applyI18n();
loadConfig().then(fetchPolls);
