const form = document.getElementById("login-form");
const message = document.getElementById("login-message");
const nextPath = new URLSearchParams(window.location.search).get("next");

function resolveErrorMessage(result) {
  if (!result) {
    return "Giris yapilamadi.";
  }

  if (typeof result.detail === "string") {
    return result.detail;
  }

  if (Array.isArray(result.detail) && result.detail.length) {
    const first = result.detail[0];
    if (first && first.msg) {
      return first.msg;
    }
  }

  if (typeof result.message === "string") {
    return result.message;
  }

  return "Giris yapilamadi.";
}

function resolveNextUrl() {
  if (!nextPath) {
    return "/";
  }
  if (!nextPath.startsWith("/")) {
    return "/";
  }
  return nextPath;
}

if (form) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const formData = new FormData(form);
    const payload = {
      username: formData.get("username"),
      student_no: formData.get("student_no") || null,
      email: formData.get("email") || null,
    };

    const response = await fetch("/api/auth/login-or-register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const result = await response.json();
    if (!response.ok) {
      message.textContent = resolveErrorMessage(result);
      return;
    }

    localStorage.setItem("session_token", result.session_token);
    localStorage.setItem("username", result.username);
    message.textContent = "Giris basarili. Oyuna yonlendiriliyorsunuz.";

    setTimeout(() => {
      window.location.href = resolveNextUrl();
    }, 600);
  });
}
