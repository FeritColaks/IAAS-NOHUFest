const sessionToken = localStorage.getItem("session_token");
const loginAction = document.getElementById("login-action");
const welcomeText = document.getElementById("welcome-text");
const completedGamesList = document.getElementById("completed-games-list");

function renderCompletedGames(items) {
  if (!completedGamesList) {
    return;
  }

  if (!items.length) {
    completedGamesList.innerHTML = '<li class="muted">Henuz tamamlanan bir oyunun yok.</li>';
    return;
  }

  completedGamesList.innerHTML = items
    .map(
      (item) => `
        <li>
          <strong>${item.name}</strong>
          <div class="muted">${item.score} puan</div>
        </li>
      `
    )
    .join("");
}

async function loadPlayerState() {
  if (!loginAction || !welcomeText || !completedGamesList) {
    return;
  }

  if (!sessionToken) {
    renderCompletedGames([]);
    return;
  }

  const response = await fetch(`/api/auth/me?session_token=${encodeURIComponent(sessionToken)}`);
  if (!response.ok) {
    localStorage.removeItem("session_token");
    localStorage.removeItem("username");
    renderCompletedGames([]);
    return;
  }

  const result = await response.json();
  loginAction.textContent = "Oturum Acik";
  loginAction.setAttribute("aria-disabled", "true");
  loginAction.style.pointerEvents = "none";
  loginAction.style.opacity = "0.7";
  welcomeText.textContent = `${result.username}, toplam puanin ${result.total_score}. Oyunlara giris icin bugunun QR kodunu okutmalisin.`;
  renderCompletedGames(result.completed_games);
}

loadPlayerState();
