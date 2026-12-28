// Abu Ali Browser operator console (served by the loopback bridge).
const $ = (id) => document.getElementById(id);

async function api(path, options = {}) {
  const token = $("token").value.trim();
  const res = await fetch(path, {
    ...options,
    headers: { "Content-Type": "application/json", "X-Browser-Token": token, ...(options.headers || {}) },
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(body.error || `HTTP ${res.status}`);
  return body;
}

$("diagnose").addEventListener("click", async () => {
  const out = $("result");
  out.textContent = "جارٍ التشخيص…";
  try {
    const data = await api("/diagnose", {
      method: "POST",
      body: JSON.stringify({ html: $("html").value, url: $("url").value }),
    });
    out.textContent = JSON.stringify(data, null, 2);
  } catch (e) {
    out.textContent = "خطأ: " + e.message;
  }
});

$("navigateLive").addEventListener("click", async () => {
  const out = $("result");
  out.textContent = "جارٍ فتح الصفحة في Chromium…";
  try {
    const data = await api("/navigate-live", {
      method: "POST",
      body: JSON.stringify({ url: $("url").value, screenshot: $("screenshot").checked }),
    });
    out.textContent = JSON.stringify(data, null, 2);
    loadTabs();
  } catch (e) {
    out.textContent = "خطأ: " + e.message;
  }
});

async function loadTabs() {
  try {
    const data = await api("/tabs");
    $("tabs").innerHTML = "";
    for (const tab of data.tabs || []) {
      const li = document.createElement("li");
      li.textContent = `${tab.id} — ${tab.url || "(بدون رابط)"} [${tab.status}]`;
      $("tabs").appendChild(li);
    }
  } catch {
    $("tabs").innerHTML = "<li>أدخل رمز الجسر لعرض التبويبات</li>";
  }
}
loadTabs();
