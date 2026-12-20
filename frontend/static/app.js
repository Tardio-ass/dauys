const LANGS = ["ru", "kz", "en"];
let lang = "ru";
let pollsCache = [];
let mode = "simulation";
let statusTimer = null;
let pickedOption = false;
let options = ["Meetup", "Workshop", "Hackathon prizes"];

const I18N = {
  ru: {
    pass_ok: "Анонимный пропуск получен: сервер подписал его вслепую и не знает, чей он",
    btn_close: "Закрыть опрос", turnout: "Явка", refs_open: "Идёт голосование: ссылки на платежи скрыты, чтобы платёжный сервис не видел выбор. Они опубликуются после закрытия.", refs_closed: "Опрос закрыт: протокол с платежами опубликован, его может проверить любой.", poll_closed: "Опрос закрыт",
    btn_example: "Заполнить примером", more_settings: "Переводы и ID опроса", btn_copy: "Скопировать все коды", btn_see_results: "Смотреть результаты →", btn_quick: "Проверить этот опрос",
    option_ph: "+ вариант и Enter", copied: "Коды скопированы", created: "Опрос создан! Нажмите на код, чтобы проголосовать", code_filled: "Код вставлен — выберите вариант", need_options: "Нужно минимум 2 варианта", pick_option: "Выберите вариант", token_needed: "Введите админ-токен",
    p_private: "Тайно", p_one: "1 код = 1 голос", p_verify: "Проверяемо", s_code: "Код", s_pay: "Оплата", s_done: "Засчитан",
    tagline: "1 человек = 1 голос · тайно · проверяемо · built on Zcash",
    nav_create: "Создать опрос", nav_vote: "Голосовать", nav_results: "Результаты", nav_verify: "Проверка",
    intro_title: "Тайное голосование для Zcash-сообществ",
    intro_text: "Каждый участник получает одноразовый код. Голос — это приватная (shielded) транзакция Zcash. Никто не видит, кто как голосовал, а итог может пересчитать любой.",
    sim_warning: "РЕЖИМ СИМУЛЯЦИИ: на сервере нет ключа CipherPay, реальных платежей нет.",
    create_title: "Создать опрос", f_admin: "Админ-токен", f_id: "ID опроса", f_title_ru: "Вопрос", f_title_kz: "Вопрос (KZ)",
    f_title_en: "Вопрос (EN)", f_options: "Варианты ответа", f_voters: "Число участников", btn_create: "Создать опрос",
    codes_hint: "Коды показываются ОДИН раз — на сервере хранятся только хэши. Нажмите на код, чтобы сразу им проголосовать.",
    vote_title: "Голосовать", f_poll: "Опрос", f_code: "Ваш код", f_option: "Вариант", btn_vote: "Перейти к оплате голоса",
    pay_hint: "Оплатите голос из любого shielded-кошелька Zcash. Голос засчитается автоматически после подтверждения в сети.",
    pay_open: "Открыть страницу оплаты",
    results_title: "Результаты", verify_title: "Проверка",
    verify_hint: "Загрузите опубликованный протокол и пересчитайте голоса сами. Проверка «онлайн» дополнительно спрашивает платёжный сервис о каждой транзакции.",
    btn_load: "Загрузить протокол", btn_verify: "Пересчитать", btn_live: "Проверить платежи онлайн", details: "Детали",
    footer: "Dauys Club · Zcash shielded payments via CipherPay · open-source hackathon prototype",
    no_polls: "Пока нет опросов", votes: "голосов", of_voters: "из", participants: "участников", commitment: "Отпечаток списка кодов (SHA-256):",
    st_pending: "Ждём оплату…", st_detected: "Транзакция найдена, ждём подтверждения…", st_confirmed: "Голос засчитан",
    st_expired: "Счёт истёк. Проголосуйте ещё раз.", st_duplicate_rejected: "Этот код уже голосовал — голос не засчитан.",
    st_late_rejected: "Опрос закрыт — голос не засчитан.", ok: "СОВПАДАЕТ: протокол корректен", fail: "РАСХОЖДЕНИЕ: ",
    net: "Сеть", sim: "СИМУЛЯЦИЯ", live: "LIVE", err_json: "Ошибка JSON: ", closed: "закрыт",
  },
  kz: {
    pass_ok: "Анонимді рұқсат алынды: сервер оған соқыр қол қойды және оның кімдікі екенін білмейді",
    btn_close: "Сауалнаманы жабу", turnout: "Белсенділік", refs_open: "Дауыс беру жүріп жатыр: төлем сілтемелері жасырын, төлем сервисі таңдауды көрмейді. Жабылғаннан кейін жарияланады.", refs_closed: "Сауалнама жабық: төлемдері бар хаттама жарияланды, оны кез келген адам тексере алады.", poll_closed: "Сауалнама жабылды",
    btn_example: "Мысалмен толтыру", more_settings: "Аудармалар және ID", btn_copy: "Барлық кодтарды көшіру", btn_see_results: "Нәтижелерді көру →", btn_quick: "Осы сауалнаманы тексеру",
    option_ph: "+ нұсқа және Enter", copied: "Кодтар көшірілді", created: "Сауалнама құрылды! Дауыс беру үшін кодты басыңыз", code_filled: "Код қойылды — нұсқаны таңдаңыз", need_options: "Кемінде 2 нұсқа керек", pick_option: "Нұсқаны таңдаңыз", token_needed: "Әкімші токенін енгізіңіз",
    p_private: "Құпия", p_one: "1 код = 1 дауыс", p_verify: "Тексеріледі", s_code: "Код", s_pay: "Төлем", s_done: "Есептелді",
    tagline: "1 адам = 1 дауыс · құпия · тексеруге болады · built on Zcash",
    nav_create: "Сауалнама құру", nav_vote: "Дауыс беру", nav_results: "Нәтижелер", nav_verify: "Тексеру",
    intro_title: "Zcash қауымдастықтарына арналған құпия дауыс беру",
    intro_text: "Әр қатысушы бір реттік код алады. Дауыс — Zcash-тың жасырын (shielded) транзакциясы. Кімнің қалай дауыс бергенін ешкім көрмейді, ал қорытындыны кез келген адам қайта санай алады.",
    sim_warning: "СИМУЛЯЦИЯ РЕЖИМІ: серверде CipherPay кілті жоқ, нақты төлем жоқ.",
    create_title: "Сауалнама құру", f_admin: "Әкімші токені", f_id: "Сауалнама ID", f_title_ru: "Сұрақ", f_title_kz: "Сұрақ (KZ)",
    f_title_en: "Сұрақ (EN)", f_options: "Жауап нұсқалары", f_voters: "Қатысушылар саны", btn_create: "Сауалнама құру",
    codes_hint: "Кодтар тек БІР рет көрсетіледі — серверде тек хэштер сақталады. Дауыс беру үшін кодты басыңыз.",
    vote_title: "Дауыс беру", f_poll: "Сауалнама", f_code: "Сіздің кодыңыз", f_option: "Нұсқа", btn_vote: "Дауысты төлеуге өту",
    pay_hint: "Дауысты кез келген shielded Zcash әмиянынан төлеңіз. Желіде расталғаннан кейін дауыс автоматты түрде есептеледі.",
    pay_open: "Төлем бетін ашу",
    results_title: "Нәтижелер", verify_title: "Тексеру",
    verify_hint: "Жарияланған хаттаманы жүктеп, дауыстарды өзіңіз қайта санаңыз. Онлайн тексеру әр транзакция туралы төлем сервисінен қосымша сұрайды.",
    btn_load: "Хаттаманы жүктеу", btn_verify: "Қайта санау", btn_live: "Төлемдерді онлайн тексеру", details: "Толығырақ",
    footer: "Dauys Club · Zcash shielded payments via CipherPay · open-source hackathon prototype",
    no_polls: "Әзірге сауалнама жоқ", votes: "дауыс", of_voters: "/", participants: "қатысушы", commitment: "Кодтар тізімінің ізі (SHA-256):",
    st_pending: "Төлем күтілуде…", st_detected: "Транзакция табылды, растау күтілуде…", st_confirmed: "Дауыс есептелді",
    st_expired: "Шоттың мерзімі өтті. Қайта дауыс беріңіз.", st_duplicate_rejected: "Бұл код бұрын дауыс берген — дауыс есептелмеді.",
    st_late_rejected: "Сауалнама жабылған — дауыс есептелмеді.", ok: "СӘЙКЕС: хаттама дұрыс", fail: "СӘЙКЕССІЗДІК: ",
    net: "Желі", sim: "СИМУЛЯЦИЯ", live: "LIVE", err_json: "JSON қатесі: ", closed: "жабық",
  },
  en: {
    pass_ok: "Anonymous pass received: the server signed it blindly and does not know whose it is",
    btn_close: "Close poll", turnout: "Turnout", refs_open: "Voting is open: payment references are hidden so the payment processor cannot see choices. They are published when the poll closes.", refs_closed: "Poll closed: the protocol with payment references is published and anyone can verify it.", poll_closed: "Poll closed",
    btn_example: "Fill with an example", more_settings: "Translations & poll ID", btn_copy: "Copy all codes", btn_see_results: "See results →", btn_quick: "Verify this poll",
    option_ph: "+ option, then Enter", copied: "Codes copied", created: "Poll created! Click a code to vote with it", code_filled: "Code filled in — pick an option", need_options: "Add at least 2 options", pick_option: "Pick an option", token_needed: "Enter the admin token",
    p_private: "Private", p_one: "1 code = 1 vote", p_verify: "Verifiable", s_code: "Code", s_pay: "Payment", s_done: "Counted",
    tagline: "1 person = 1 vote · private · verifiable · built on Zcash",
    nav_create: "Create poll", nav_vote: "Vote", nav_results: "Results", nav_verify: "Verify",
    intro_title: "Private voting for Zcash communities",
    intro_text: "Every member gets a one-time code. A vote is a shielded Zcash transaction. Nobody can see who voted for what, and anyone can recount the result.",
    sim_warning: "SIMULATION MODE: the server has no CipherPay key, no real payments are made.",
    create_title: "Create a poll", f_admin: "Admin token", f_id: "Poll ID", f_title_ru: "Question", f_title_kz: "Question (KZ)",
    f_title_en: "Question (EN)", f_options: "Answer options", f_voters: "Number of members", btn_create: "Create poll",
    codes_hint: "Codes are shown ONCE — the server keeps only their hashes. Click a code to vote with it right away.",
    vote_title: "Vote", f_poll: "Poll", f_code: "Your code", f_option: "Option", btn_vote: "Continue to vote payment",
    pay_hint: "Pay for your vote from any shielded Zcash wallet. It is counted automatically once confirmed on-chain.",
    pay_open: "Open payment page",
    results_title: "Results", verify_title: "Verify",
    verify_hint: "Load the published protocol and recount the votes yourself. The live check also asks the payment processor about every transaction.",
    btn_load: "Load protocol", btn_verify: "Recount", btn_live: "Check payments live", details: "Details",
    footer: "Dauys Club · Zcash shielded payments via CipherPay · open-source hackathon prototype",
    no_polls: "No polls yet", votes: "votes", of_voters: "of", participants: "members", commitment: "Voter-list fingerprint (SHA-256):",
    st_pending: "Waiting for payment…", st_detected: "Transaction seen, waiting for confirmation…", st_confirmed: "Vote counted",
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
  $("langToggle").textContent = lang.toUpperCase();
  if ($("optionInput")) $("optionInput").placeholder = t("option_ph");
  document.documentElement.lang = lang === "kz" ? "kk" : lang;
}

function pollTitle(p) { return (lang === "kz" ? p.title_kz : lang === "en" ? p.title_en : p.title_ru) || p.title_ru; }

async function loadConfig() {
  const cfg = await api("/api/config");
  mode = cfg.mode;
  const badge = $("modeBadge");
  const dot = document.createElement("i"); dot.className = "dot";
  badge.replaceChildren(dot, document.createTextNode(mode === "simulation" ? t("sim") : t("live")));
  badge.classList.toggle("is-live", mode !== "simulation");
  badge.classList.toggle("is-sim", mode === "simulation");
  $("networkBadge").textContent = `${t("net")}: ${cfg.network}`;
  $("simWarning").hidden = mode !== "simulation";
}

function setRoute(route) {
  document.querySelectorAll(".tab").forEach((x) => x.classList.toggle("active", x.dataset.route === route));
  $(`page-${route}`)?.scrollIntoView({ behavior: "smooth", block: "center" });
  if (route === "results") fetchPolls();
}

function fillSelect(sel, items, valueOf, labelOf) {
  const prev = sel.value;
  sel.replaceChildren();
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
  renderOptionCards(poll?.options || []);
}

function renderOptionCards(options) {
  const box = $("optionCards");
  if (!box) return;
  box.replaceChildren();
  options.forEach((o, i) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "option-card" + ($("voteOptionSelect").value === o && pickedOption ? " picked" : "");
    b.style.animationDelay = `${i * 0.05}s`;
    const dot = document.createElement("i");
    const label = document.createElement("span"); label.textContent = o;
    b.append(dot, label);
    b.addEventListener("click", () => {
      $("voteOptionSelect").value = o;
      pickedOption = true;
      box.querySelectorAll(".option-card").forEach((x) => x.classList.toggle("picked", x === b));
    });
    box.append(b);
  });
}

let lastResultsKey = "";
function renderResults() {
  const poll = currentPoll("resultsPollSelect");
  const box = $("resultsSummary");
  const key = JSON.stringify([lang, poll?.id, poll?.votes, poll?.tally, poll?.status]);
  renderResultsFoot(poll);
  if (key === lastResultsKey && box.childElementCount) return;
  lastResultsKey = key;
  box.replaceChildren();
  if (!poll) { box.textContent = t("no_polls"); return; }
  const header = document.createElement("div");
  header.className = "summary-header";
  header.textContent = `${pollTitle(poll)} · ${poll.votes} ${t("votes")} ${t("of_voters")} ${poll.voters} ${t("participants")}`;
  box.append(header);
  const turnoutPct = poll.voters ? Math.round((100 * poll.votes) / poll.voters) : 0;
  const turnout = document.createElement("div");
  turnout.className = "turnout";
  const tl = document.createElement("span"); tl.textContent = `${t("turnout")}: ${poll.votes} / ${poll.voters} · ${turnoutPct}%`;
  const ring = document.createElement("div"); ring.className = "turnout-track";
  const fillT = document.createElement("div"); fillT.className = "turnout-fill";
  ring.append(fillT); turnout.append(tl, ring); box.append(turnout);
  requestAnimationFrame(() => requestAnimationFrame(() => { fillT.style.width = `${turnoutPct}%`; }));
  const max = Math.max(1, ...poll.options.map((o) => poll.tally[o] || 0));
  poll.options.forEach((name, i) => {
    const n = poll.tally[name] || 0;
    const pct = poll.votes ? (100 * n) / poll.votes : 0;
    const row = document.createElement("div");
    row.className = "bar-row" + (n && n === max ? " leader" : "");
    const top = document.createElement("div"); top.className = "bar-top";
    const a = document.createElement("span"); a.textContent = name;
    const b = document.createElement("b"); b.textContent = `${n} · ${pct.toFixed(0)}%`;
    top.append(a, b);
    const track = document.createElement("div"); track.className = "bar-track";
    const fill = document.createElement("div"); fill.className = "bar-fill"; fill.style.setProperty("--c", i);
    track.append(fill);
    row.append(top, track);
    box.append(row);
    requestAnimationFrame(() => requestAnimationFrame(() => { fill.style.width = `${Math.max(pct, n ? 4 : 0)}%`; }));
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
  const step = status === "confirmed" ? "done" : ["pending", "detected"].includes(status) ? "pay" : "code";
  setStep(step);
  if (status === "confirmed" && !el.dataset.party) { el.dataset.party = "1"; confetti(); $("seeResultsBtn").hidden = false; }
}

function setStep(step) {
  const order = ["code", "pay", "done"];
  const idx = order.indexOf(step);
  document.querySelectorAll("#voteProgress li").forEach((li) => {
    const i = order.indexOf(li.dataset.step);
    li.classList.toggle("done", i < idx || (step === "done" && i === idx));
    li.classList.toggle("active", i === idx && step !== "done");
  });
}

function confetti() {
  const box = $("confetti");
  if (!box) return;
  box.replaceChildren();
  const colors = ["#F4B728", "#7CF2C3", "#8AB4FF", "#FF8FB1", "#ffffff"];
  for (let i = 0; i < 70; i++) {
    const p = document.createElement("i");
    p.style.left = `${Math.random() * 100}%`;
    p.style.background = colors[i % colors.length];
    p.style.animationDelay = `${Math.random() * 0.4}s`;
    p.style.setProperty("--x", `${(Math.random() - 0.5) * 220}px`);
    p.style.setProperty("--r", `${Math.random() * 720}deg`);
    box.append(p);
  }
  setTimeout(() => box.replaceChildren(), 2600);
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

$("navTabs").addEventListener("click", (e) => { const b = e.target.closest(".tab"); if (b) setRoute(b.dataset.route); });
$("langToggle").addEventListener("click", () => {
  lang = LANGS[(LANGS.indexOf(lang) + 1) % LANGS.length];
  applyI18n(); loadConfig(); fetchPolls();
});
$("votePollSelect").addEventListener("change", syncVoteOptions);
$("resultsPollSelect").addEventListener("change", renderResults);

$("createPollForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const ru = String(fd.get("title_ru")).trim();
  if (options.length < 2) return toast(t("need_options"), "fail");
  const admin = String(fd.get("admin"));
  if (!admin) return toast(t("token_needed"), "fail");
  const body = {
    id: String(fd.get("id") || "").trim() || `poll-${Date.now().toString(36)}`,
    title_ru: ru,
    title_kz: String(fd.get("title_kz") || "").trim() || ru,
    title_en: String(fd.get("title_en") || "").trim() || ru,
    options: [...options],
    voters: Number(fd.get("voters")),
    blind: true,  // codes become invites; votes use anonymous blind-signed passes
  };
  try {
    const data = await api("/api/polls", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Admin-Token": admin },
      body: JSON.stringify(body),
    });
    try { sessionStorage.setItem("dauys_admin", admin); } catch {}
    renderCodes(data.codes, body.id);
    $("createOutput").textContent = "";
    await fetchPolls();
    toast(t("created"), "ok");
  } catch (err) { $("createOutput").textContent = err.message; toast(err.message, "fail"); }
});

function renderCodes(codes, pollId) {
  $("codesBox").hidden = false;
  const box = $("codesList");
  box.replaceChildren();
  box.dataset.codes = codes.join("\n");
  codes.forEach((c, i) => {
    const b = document.createElement("button");
    b.type = "button"; b.className = "code-chip"; b.textContent = c;
    b.style.animationDelay = `${i * 0.04}s`;
    b.addEventListener("click", () => useCode(c, pollId, b));
    box.append(b);
  });
}

function useCode(code, pollId, chip) {
  $("votePollSelect").value = pollId;
  syncVoteOptions();
  $("voteCode").value = code;
  pickedOption = false;
  renderOptionCards(currentPoll("votePollSelect")?.options || []);
  $("payBox").hidden = true;
  $("voteOutput").textContent = "";
  setStep("code");
  chip?.classList.add("used");
  setRoute("vote");
  toast(t("code_filled"), "ok");
}

function renderOptionChips() {
  const box = $("optionChips");
  box.replaceChildren();
  options.forEach((o, i) => {
    const c = document.createElement("span"); c.className = "chip";
    const label = document.createElement("span"); label.textContent = o;
    const x = document.createElement("button"); x.type = "button"; x.textContent = "×"; x.title = "remove";
    x.addEventListener("click", () => { options.splice(i, 1); renderOptionChips(); });
    c.append(label, x);
    box.append(c);
  });
  document.querySelector('#createPollForm input[name="options"]').value = options.join(",");
}

function addOption() {
  const inp = $("optionInput");
  inp.value.split(",").map((v) => v.trim()).filter(Boolean).forEach((v) => {
    if (!options.includes(v) && options.length < 10) options.push(v);
  });
  inp.value = "";
  renderOptionChips();
}

const EXAMPLES = {
  ru: [["Какой ивент провести в декабре?", ["Хакатон", "Митап", "Воркшоп по Zcash"]],
       ["Куда потратить фонд клуба?", ["Призы хакатона", "Мерч", "Пицца на митап"]],
       ["Время следующей встречи?", ["Пятница 18:00", "Суббота 12:00", "Воскресенье 16:00"]]],
  kz: [["Желтоқсанда қандай іс-шара өткіземіз?", ["Хакатон", "Митап", "Zcash воркшопы"]],
       ["Клуб қорын неге жұмсаймыз?", ["Хакатон жүлделері", "Мерч", "Митапқа пицца"]]],
  en: [["Which event should we host in December?", ["Hackathon", "Meetup", "Zcash workshop"]],
       ["How should we spend the club fund?", ["Hackathon prizes", "Merch", "Meetup pizza"]]],
};

$("fillExampleBtn").addEventListener("click", () => {
  const list = EXAMPLES[lang];
  const [q, opts] = list[Math.floor(Math.random() * list.length)];
  const f = $("createPollForm");
  f.title_ru.value = q;
  options = [...opts];
  renderOptionChips();
  f.voters.value = 5;
  f.title_ru.classList.add("flash"); setTimeout(() => f.title_ru.classList.remove("flash"), 700);
  if (!f.admin.value) f.admin.focus();
});
$("optionAddBtn").addEventListener("click", addOption);
$("optionInput").addEventListener("keydown", (e) => { if (e.key === "Enter") { e.preventDefault(); addOption(); } });
document.querySelectorAll(".stepper button").forEach((b) => b.addEventListener("click", () => {
  const inp = b.parentElement.querySelector("input");
  inp.value = Math.min(1000, Math.max(1, Number(inp.value || 1) + Number(b.dataset.step)));
}));
$("copyCodesBtn").addEventListener("click", async () => {
  try { await navigator.clipboard.writeText($("codesList").dataset.codes || ""); toast(t("copied"), "ok"); }
  catch (err) { toast(err.message, "fail"); }
});
$("voteCode").addEventListener("input", (e) => {
  const raw = e.target.value.toUpperCase().replace(/[^A-Z0-9]/g, "").slice(0, 12);
  e.target.value = raw.match(/.{1,4}/g)?.join("-") || "";
});
$("seeResultsBtn").addEventListener("click", () => {
  $("resultsPollSelect").value = $("votePollSelect").value;
  renderResults();
  setRoute("results");
});

function renderResultsFoot(poll) {
  const note = $("refsNote"), btn = $("closePollBtn");
  if (!note || !btn) return;
  if (!poll) { note.textContent = ""; btn.hidden = true; return; }
  const open = poll.status === "open";
  note.textContent = open ? t("refs_open") : t("refs_closed");
  note.className = `refs-note ${open ? "is-open" : "is-closed"}`;
  btn.hidden = !open;
}

$("closePollBtn").addEventListener("click", async () => {
  const poll = currentPoll("resultsPollSelect");
  const admin = $("createPollForm").admin.value;
  if (!poll) return;
  if (!admin) { toast(t("token_needed"), "fail"); setRoute("create"); $("createPollForm").admin.focus(); return; }
  try {
    await api(`/api/polls/${encodeURIComponent(poll.id)}/close`, { method: "POST", headers: { "X-Admin-Token": admin } });
    toast(t("poll_closed"), "ok");
    await fetchPolls();
  } catch (err) { toast(err.message, "fail"); }
});

function toast(msg, kind = "ok") {
  const box = $("toasts");
  const el = document.createElement("div");
  el.className = `toast ${kind}`;
  el.textContent = msg;
  box.append(el);
  setTimeout(() => el.classList.add("out"), 2800);
  setTimeout(() => el.remove(), 3300);
}

// ---------- anonymous voting passes (blind RSA, see backend/blind.py) ----------
const hexToBig = (h) => BigInt("0x" + h);
const bigToHex = (x) => x.toString(16);
function modPow(b, e, m) { let r = 1n; b %= m; while (e > 0n) { if (e & 1n) r = (r * b) % m; b = (b * b) % m; e >>= 1n; } return r; }
function modInv(a, m) {
  let [r0, r1, s0, s1] = [a % m, m, 1n, 0n];
  while (r1 !== 0n) { const q = r0 / r1; [r0, r1] = [r1, r0 - q * r1]; [s0, s1] = [s1, s0 - q * s1]; }
  if (r0 !== 1n) throw new Error("not invertible");
  return ((s0 % m) + m) % m;
}
function randomHex(bytes) { const a = new Uint8Array(bytes); crypto.getRandomValues(a); return [...a].map((x) => x.toString(16).padStart(2, "0")).join(""); }
function randomBelow(n) { const len = Math.ceil(n.toString(16).length / 2) + 8; return hexToBig(randomHex(len)) % n; }
async function fdh(pollId, token, n) {
  const msg = new TextEncoder().encode(`dauys:pass:v1:${pollId}:${token}`);
  const k = Math.ceil(n.toString(2).length / 8) + 16;
  const out = [];
  for (let i = 0; out.length < k; i++) {
    const buf = new Uint8Array(4 + msg.length);
    new DataView(buf.buffer).setUint32(0, i);
    buf.set(msg, 4);
    out.push(...new Uint8Array(await crypto.subtle.digest("SHA-256", buf)));
  }
  return hexToBig(out.slice(0, k).map((x) => x.toString(16).padStart(2, "0")).join("")) % n;
}
const normCode = (c) => c.toUpperCase().replace(/[^A-Z0-9]/g, "");
const store = {
  get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} },
};

async function getPass(poll, code) {
  if (!crypto?.subtle) throw new Error("This browser cannot create anonymous passes (needs https or localhost).");
  const key = `dauys_pass:${poll.id}:${normCode(code)}`;
  const saved = store.get(key);
  if (saved?.signature) return saved;                 // pass already made in this browser
  const n = hexToBig(poll.pass_key.n), e = BigInt(poll.pass_key.e);
  let st = saved;
  if (!st?.blinded) {
    const token = randomHex(32);
    const m = await fdh(poll.id, token, n);
    let r; do { r = randomBelow(n); } while (r < 2n);
    st = { token, r: bigToHex(r), blinded: bigToHex((m * modPow(r, e, n)) % n) };
    store.set(key, st);                               // saved before sending: a lost reply can be retried
  }
  const res = await api(`/api/polls/${encodeURIComponent(poll.id)}/pass`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ code, blinded: st.blinded }),
  });
  const s = (hexToBig(res.blind_signature) * modInv(hexToBig(st.r), n)) % n;
  if (modPow(s, e, n) !== await fdh(poll.id, st.token, n)) throw new Error("server returned an invalid pass");
  const pass = { token: st.token, signature: bigToHex(s) };
  store.set(key, pass);                               // r and the blinded value are no longer needed
  toast(t("pass_ok"), "ok");
  return pass;
}

$("castVoteBtn").addEventListener("click", async () => {
  const pollId = $("votePollSelect").value;
  const poll = pollsCache.find((p) => p.id === pollId);
  $("voteOutput").textContent = "";
  if (!pickedOption) { toast(t("pick_option"), "fail"); $("optionCards").classList.add("shake"); setTimeout(() => $("optionCards").classList.remove("shake"), 500); return; }
  const code = $("voteCode").value.trim();
  try {
    let body = { code, option: $("voteOptionSelect").value };
    if (poll?.blind) {
      const pass = await getPass(poll, code);
      body = { token: pass.token, signature: pass.signature, option: body.option };  // the invite code is NOT sent
    }
    const data = await api(`/api/polls/${encodeURIComponent(pollId)}/vote`, {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
    });
    $("payBox").hidden = false;
    delete $("voteStatus").dataset.party;
    $("payLink").href = data.checkout_url;
    if (data.price_zec) $("payLink").textContent = `${t("pay_open")} · ${Number(data.price_zec).toFixed(8)} ZEC`;
    $("seeResultsBtn").hidden = true;
    setStep("pay");
    watchBallot(data.invoice_id);
  } catch (err) { $("voteOutput").textContent = err.message; toast(err.message, "fail"); }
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

$("quickVerifyBtn").addEventListener("click", async () => {
  const poll = currentPoll("resultsPollSelect");
  if (!poll) return;
  try {
    const proto = await api(`/api/polls/${encodeURIComponent(poll.id)}/protocol`);
    $("verifyPayload").value = JSON.stringify(proto, null, 2);
    showVerdict(await api("/api/verify", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(proto) }));
  } catch (err) { $("verifyVerdict").className = "verdict fail"; $("verifyVerdict").textContent = err.message; }
});

// highlight the tab of the section in view
const observer = new IntersectionObserver((entries) => {
  entries.forEach((en) => {
    if (en.isIntersecting) {
      const route = en.target.id.replace("page-", "");
      document.querySelectorAll(".tab").forEach((x) => x.classList.toggle("active", x.dataset.route === route));
    }
  });
}, { threshold: 0.6 });
document.querySelectorAll(".page").forEach((p) => observer.observe(p));

// keep results fresh while the page is open
setInterval(() => { if (!document.hidden) fetchPolls().catch(() => {}); }, 15000);

try { const saved = sessionStorage.getItem("dauys_admin"); if (saved) $("createPollForm").admin.value = saved; } catch {}
renderOptionChips();
applyI18n();
loadConfig().then(fetchPolls);
