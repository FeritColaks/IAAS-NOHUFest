const startButton = document.getElementById("start-game");
const messageBox = document.getElementById("game-message");
const stage = document.getElementById("game-stage");
const scoreEl = document.getElementById("current-score");
const timeEl = document.getElementById("time-left");
const maxScoreEl = document.getElementById("max-score");
const hudEl = document.querySelector(".game-hud");

const sessionToken = localStorage.getItem("session_token");
const configuredMaxScore = Number(window.GAME_MAX_SCORE);
const maxScore = Number.isFinite(configuredMaxScore) ? configuredMaxScore : 100;
const durations = { QR1: 30, QR2: 45, QR3: 40, QR4: 35 };
const HOME_REDIRECT_DELAY_MS = 1800;

let playToken = null;
let gameTimer = null;
let gameCleanup = null;
let currentScore = 0;
let timeLeft = 0;
let isRunning = false;
let isSubmitting = false;

function extractErrorMessage(result, fallback) {
  if (!result) return fallback;
  if (typeof result.detail === "string") return result.detail;
  if (Array.isArray(result.detail) && result.detail[0] && result.detail[0].msg) return result.detail[0].msg;
  if (typeof result.message === "string") return result.message;
  return fallback;
}

function setMessage(text) {
  messageBox.textContent = text;
}

function addScore(value) {
  const nextScore = Math.max(0, currentScore + value);
  currentScore = maxScore > 0 ? Math.min(maxScore, nextScore) : nextScore;
  scoreEl.textContent = String(currentScore);
}

function stopTimer() {
  if (gameTimer) {
    clearInterval(gameTimer);
    gameTimer = null;
  }
}

function cleanupGame() {
  if (typeof gameCleanup === "function") {
    gameCleanup();
  }
  gameCleanup = null;
}

function endGame() {
  if (!isRunning || isSubmitting) {
    return;
  }
  isRunning = false;
  stopTimer();
  cleanupGame();
  submitScore();
}

function startRoundTimer(seconds) {
  timeLeft = seconds;
  timeEl.textContent = String(timeLeft);
  gameTimer = setInterval(() => {
    timeLeft -= 1;
    timeEl.textContent = String(Math.max(0, timeLeft));
    if (timeLeft <= 0) {
      endGame();
    }
  }, 1000);
}

function clearStage() {
  stage.innerHTML = "";
}

function redirectToHome(delay = HOME_REDIRECT_DELAY_MS) {
  window.setTimeout(() => {
    window.location.href = "/";
  }, delay);
}

const reflexHolePositions = [
  { left: 18.5, top: 30.5 },
  { left: 49.5, top: 29.8 },
  { left: 78.2, top: 30.1 },
  { left: 17.5, top: 52.5 },
  { left: 49.7, top: 51.9 },
  { left: 79.1, top: 51.7 },
  { left: 17.4, top: 77.6 },
  { left: 50.0, top: 77.2 },
  { left: 79.0, top: 76.9 },
];

function buildReflexBoard(onHoleClick) {
  clearStage();

  const board = document.createElement("div");
  board.className = "reflex-board";
  board.style.backgroundImage = "url('/static/assets/bahce-refleksi/background.png')";
  stage.appendChild(board);

  const holes = reflexHolePositions.map((position, index) => {
    const hole = document.createElement("button");
    hole.type = "button";
    hole.className = "reflex-hole";
    hole.style.left = `${position.left}%`;
    hole.style.top = `${position.top}%`;
    hole.setAttribute("aria-label", `${index + 1}. cukur`);

    const mole = document.createElement("span");
    mole.className = "reflex-mole variant-1";
    hole.appendChild(mole);

    if (typeof onHoleClick === "function") {
      hole.addEventListener("click", () => onHoleClick(hole, mole));
    }

    board.appendChild(hole);
    return hole;
  });

  return { board, holes };
}

function renderReflexPreview() {
  buildReflexBoard();
}

function createReflexGame() {
  const { holes } = buildReflexBoard((hole, mole) => {
    if (!isRunning || hole !== activeHole || hole.classList.contains("whacked")) {
      return;
    }
    addScore(10);
    hole.classList.add("whacked");
    mole.className = "reflex-mole variant-3";
    if (hideTimer) {
      clearTimeout(hideTimer);
    }
    hideTimer = setTimeout(() => {
      hole.classList.remove("active", "whacked");
      activeHole = null;
    }, 250);
  });

  let spawnTimer = null;
  let hideTimer = null;
  let activeHole = null;

  function hideActiveHole() {
    if (!activeHole) {
      return;
    }
    activeHole.classList.remove("active", "whacked");
    activeHole = null;
  }

  function spawnTarget() {
    if (!isRunning) return;
    hideActiveHole();
    const nextHole = holes[Math.floor(Math.random() * holes.length)];
    const mole = nextHole.querySelector(".reflex-mole");
    mole.className = Math.random() > 0.5 ? "reflex-mole variant-1" : "reflex-mole variant-2";
    nextHole.classList.add("active");
    activeHole = nextHole;
    if (hideTimer) {
      clearTimeout(hideTimer);
    }
    hideTimer = setTimeout(() => {
      hideActiveHole();
    }, 850);
  }

  spawnTarget();
  spawnTimer = setInterval(spawnTarget, 950);

  return () => {
    if (spawnTimer) clearInterval(spawnTimer);
    if (hideTimer) clearTimeout(hideTimer);
    holes.forEach((hole) => hole.classList.remove("active", "whacked"));
  };
}

function createMemoryGame() {
  clearStage();
  const symbols = ["Bugday", "Domates", "Havuc", "Cilek"];
  const deck = [...symbols, ...symbols]
    .sort(() => Math.random() - 0.5)
    .map((symbol, index) => ({ id: index, symbol, matched: false }));

  const board = document.createElement("div");
  board.className = "memory-grid";
  stage.appendChild(board);

  let firstCard = null;
  let lockBoard = false;
  let matchedCount = 0;

  deck.forEach((cardData) => {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "memory-card";
    card.textContent = "?";
    card.dataset.symbol = cardData.symbol;
    card.dataset.id = String(cardData.id);

    card.addEventListener("click", () => {
      if (!isRunning || lockBoard || card.classList.contains("open") || card.classList.contains("matched")) {
        return;
      }

      card.classList.add("open");
      card.textContent = cardData.symbol;

      if (!firstCard) {
        firstCard = card;
        return;
      }

      lockBoard = true;
      const secondCard = card;
      const isMatch = firstCard.dataset.symbol === secondCard.dataset.symbol;

      if (isMatch) {
        firstCard.classList.add("matched");
        secondCard.classList.add("matched");
        addScore(15);
        matchedCount += 2;
        firstCard = null;
        lockBoard = false;
        if (matchedCount === deck.length) {
          setTimeout(endGame, 300);
        }
        return;
      }

      setTimeout(() => {
        firstCard.classList.remove("open");
        firstCard.textContent = "?";
        secondCard.classList.remove("open");
        secondCard.textContent = "?";
        firstCard = null;
        lockBoard = false;
      }, 650);
    });

    board.appendChild(card);
  });

  return () => {};
}

function createQuizGame() {
  clearStage();
  const questions = [
    {
      q: "Bir ciftci kurakliga dayanikli bitki secmek istiyor. Hangisi daha mantikli olur?",
      options: ["Cok su isteyen tur", "Kisa koklu tur", "Az suyla yasayabilen tur", "Sadece golgede yasayan tur"],
      answer: 2,
    },
    {
      q: "Hangisi topragi yorabilir?",
      options: ["Surekli ayni urunu ekmek", "Dinlendirmek", "Organik madde eklemek", "Sulamayi duzenlemek"],
      answer: 0,
    },
    {
      q: "Bir ciftci 'Bu yil verim dustu' diyorsa asagidakilerden hangisi neden olabilir?",
      options: ["Kuraklik", "Hastalik", "Yanlis sulama", "Hepsi"],
      answer: 3,
    },
    {
      q: "Asagidakilerden hangisi topraga faydalidir?",
      options: ["Kontrollu gubreleme", "Copleri gommek", "Kolonya dokmek", "Gazoz sulamasi"],
      answer: 0,
    },
    {
      q: "Bir bitkinin yapraklarinin sararmasi genellikle neyin gostergesidir?",
      options: ["Besin eksikligi", "Fazla oksijen", "Asiri ruzgar", "Fazla golge"],
      answer: 0,
    },
    {
      q: "Asagidakilerden hangisi erozyonu azaltmaya yardimci olur?",
      options: ["Bitki ortusunu korumak", "Topragi surekli ciplak birakmak", "Asiri sulama yapmak", "Eğimli arazileri bos birakmak"],
      answer: 0,
    },
    {
      q: "Iklim degisikliginin tarima etkilerinden biri asagidakilerden hangisidir?",
      options: ["Kuraklik riskinin artmasi", "Mevsimlerin tamamen yok olmasi", "Topragin hareket etmesi", "Gunesin kuculmesi"],
      answer: 0,
    },
    {
      q: "Havadaki serbest azotu topraga baglayarak topragin verimini artiran bitki grubu asagidakilerden hangisidir?",
      options: ["Baklagiller", "Tahillar", "Meyve agaclari", "Yumrulu bitkiler"],
      answer: 0,
    },
    {
      q: "Bir bitkinin saglikli buyumesi icin ihtiyac duydugu uc ana makro besin elementi (N-P-K) hangi secenekte dogru verilmistir?",
      options: ["Sodyum - Fosfor - Potasyum", "Azot - Flor - Potasyum", "Azot - Fosfor - Potasyum", "Azot - Fosfor - Kalsiyum"],
      answer: 2,
    },
    {
      q: "Bitkilerde fotosentez olayinin gerceklestigi ve bitkiye yesil rengini veren pigment asagidakilerden hangisidir?",
      options: ["Hemoglobin", "Karoten", "Melanin", "Klorofil"],
      answer: 3,
    },
    {
      q: "Ayni arazide her yil farkli turde bitkilerin sirayla ekilmesi yontemine ne ad verilir?",
      options: ["Seracilik", "Ekim Nobeti (Munavebe)", "Hidroponik", "Monokultur"],
      answer: 1,
    },
  ];

  const wrapper = document.createElement("div");
  wrapper.className = "quiz-wrap";
  stage.appendChild(wrapper);

  let index = 0;

  function renderQuestion() {
    if (!isRunning) return;
    if (index >= questions.length) {
      endGame();
      return;
    }

    const item = questions[index];
    wrapper.innerHTML = "";

    const q = document.createElement("h3");
    q.className = "quiz-question";
    q.textContent = `${index + 1}. ${item.q}`;
    wrapper.appendChild(q);

    const options = document.createElement("div");
    options.className = "quiz-options";
    item.options.forEach((option, optionIndex) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "button quiz-option";
      btn.textContent = option;
      btn.addEventListener("click", () => {
        if (!isRunning) return;
        if (optionIndex === item.answer) {
          addScore(20);
        }
        index += 1;
        renderQuestion();
      });
      options.appendChild(btn);
    });
    wrapper.appendChild(options);
  }

  renderQuestion();
  return () => {};
}

function createCatchGame() {
  clearStage();
  const wrapper = document.createElement("div");
  wrapper.className = "catch-wrap";
  wrapper.innerHTML = `
    <p class="muted">Dusen urunun hangi hatta oldugunu gorup dogru hatta dokun.</p>
    <div id="catch-current" class="catch-current">Yeni urun bekleniyor...</div>
    <div class="catch-lanes">
      <button type="button" class="button catch-lane" data-lane="0">Sol Hat</button>
      <button type="button" class="button catch-lane" data-lane="1">Orta Hat</button>
      <button type="button" class="button catch-lane" data-lane="2">Sag Hat</button>
    </div>
  `;
  stage.appendChild(wrapper);

  const current = wrapper.querySelector("#catch-current");
  const lanes = Array.from(wrapper.querySelectorAll(".catch-lane"));
  const laneNames = ["Sol", "Orta", "Sag"];
  const crops = ["Domates", "Misir", "Bugday", "Biber", "Patlican"];

  let activeItem = null;
  let spawnTimer = null;
  let itemTimeout = null;

  function clearActiveItem() {
    if (itemTimeout) {
      clearTimeout(itemTimeout);
      itemTimeout = null;
    }
    activeItem = null;
    current.textContent = "Yeni urun bekleniyor...";
  }

  function spawnItem() {
    if (!isRunning) return;
    clearActiveItem();
    const lane = Math.floor(Math.random() * 3);
    const crop = crops[Math.floor(Math.random() * crops.length)];
    activeItem = { lane };
    current.textContent = `${crop} dusuyor: ${laneNames[lane]} Hat`;
    itemTimeout = setTimeout(() => {
      if (activeItem) {
        addScore(-2);
      }
      clearActiveItem();
    }, 1200);
  }

  lanes.forEach((button) => {
    button.addEventListener("click", () => {
      if (!isRunning || !activeItem) return;
      const selectedLane = Number(button.dataset.lane);
      if (selectedLane === activeItem.lane) {
        addScore(8);
      } else {
        addScore(-1);
      }
      clearActiveItem();
    });
  });

  spawnItem();
  spawnTimer = setInterval(spawnItem, 900);

  return () => {
    if (spawnTimer) clearInterval(spawnTimer);
    clearActiveItem();
  };
}

function createGameByCode(code) {
  const factories = {
    QR1: createReflexGame,
    QR2: createMemoryGame,
    QR3: createQuizGame,
    QR4: createCatchGame,
  };
  const factory = factories[code];
  if (!factory) {
    clearStage();
    stage.innerHTML = '<p class="muted">Bu oyun icin henuz mekanik tanimlanmadi.</p>';
    return () => {};
  }
  return factory();
}

async function submitScore() {
  if (!playToken) {
    setMessage("Skor kaydi icin oyun oturumu bulunamadi.");
    startButton.disabled = false;
    return;
  }

  isSubmitting = true;
  setMessage("Skor kaydediliyor...");

  const response = await fetch(`/api/games/${window.GAME_CODE}/submit-score`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      session_token: sessionToken,
      play_token: playToken,
      score: currentScore,
    }),
  });

  const result = await response.json();
  if (!response.ok) {
    setMessage(extractErrorMessage(result, "Skor gonderilemedi."));
    startButton.disabled = false;
    isSubmitting = false;
    return;
  }

  setMessage(`Skor kaydedildi: ${result.score}. Toplam puan: ${result.total_score}. Created By Ferit Colak`);
  startButton.disabled = true;
  isSubmitting = false;
  redirectToHome();
}

async function startGameSession() {
  if (isRunning || isSubmitting) return;

  const response = await fetch(`/api/games/${window.GAME_CODE}/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_token: sessionToken }),
  });

  const result = await response.json();
  if (!response.ok || !result.allowed) {
    setMessage(extractErrorMessage(result, "Oyun baslatilamadi."));
    return;
  }

  playToken = result.play_token;
  currentScore = 0;
  addScore(0);
  startButton.disabled = true;
  isRunning = true;

  const duration = durations[window.GAME_CODE] || 30;
  startRoundTimer(duration);
  gameCleanup = createGameByCode(window.GAME_CODE);
  setMessage(`${window.GAME_NAME} basladi. En yuksek puani topla.`);
}

if (!sessionToken) {
  const next = encodeURIComponent(window.location.pathname);
  window.location.href = `/login?next=${next}`;
} else {
  timeEl.textContent = String(durations[window.GAME_CODE] || 30);
  if (window.GAME_CODE === "QR1") {
    renderReflexPreview();
  }
}

if (maxScoreEl) {
  maxScoreEl.textContent = maxScore > 0 ? String(maxScore) : "Serbest";
}

startButton?.addEventListener("click", startGameSession);
