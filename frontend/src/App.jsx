import { useEffect, useState } from "react";
import "./App.css";
import { T } from "./i18n";
import SearchTab from "./SearchTab.jsx";

export default function App() {
  const [lang, setLang] = useState("en");
  const [themePref, setThemePref] = useState("system");
  const [tab, setTab] = useState("scan");
  const [preview, setPreview] = useState(null);
  const t = T[lang];

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  useEffect(() => {
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const apply = () => {
      const dark = themePref === "dark" || (themePref === "system" && mq.matches);
      document.documentElement.dataset.theme = dark ? "dark" : "light";
    };
    apply();
    mq.addEventListener("change", apply);
    return () => mq.removeEventListener("change", apply);
  }, [themePref]);

  function toggleTheme() {
    const isDark = document.documentElement.dataset.theme === "dark";
    setThemePref(isDark ? "light" : "dark");
  }

  function handleFile(e) {
    const file = e.target.files?.[0];
    if (file) setPreview(URL.createObjectURL(file));
  }

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="logo">⚖</span>
          <span>{t.brand}</span>
        </div>
        <div className="topbar-actions">
          <div className="segmented" role="group" aria-label={t.language}>
            <button className={lang === "en" ? "on" : ""} onClick={() => setLang("en")}>EN</button>
            <button className={lang === "hi" ? "on" : ""} onClick={() => setLang("hi")}>हिं</button>
          </div>
          <button className="icon-btn" onClick={toggleTheme} aria-label={t.toggleTheme} title={t.toggleTheme}>
            {document.documentElement.dataset.theme === "dark" ? "☀" : "☾"}
          </button>
        </div>
      </header>

      <main className="content">
        {tab === "scan" && (
          <section className="screen">
            <h1>{t.scanTitle}</h1>
            <p className="muted">{t.scanDesc}</p>

            <label className="dropzone">
              <input type="file" accept="image/*" capture="environment" onChange={handleFile} hidden />
              {preview ? (
                <img src={preview} alt={t.preview} className="preview" />
              ) : (
                <>
                  <span className="drop-icon">📷</span>
                  <strong>{t.upload}</strong>
                  <span className="muted small">{t.camera}</span>
                </>
              )}
            </label>
            <p className="muted small center">{t.hint}</p>

            <button className="primary wide" disabled={!preview}>{t.startCheck}</button>
            {preview && <p className="muted small center">{t.comingSoon}</p>}
          </section>
        )}

        {tab === "history" && (
          <section className="screen">
            <h1>{t.historyTitle}</h1>
            <div className="empty card">
              <span className="drop-icon">🗂</span>
              <strong>{t.emptyTitle}</strong>
              <p className="muted">{t.emptyDesc}</p>
            </div>
          </section>
        )}

        {tab === "settings" && (
          <section className="screen">
            <h1>{t.settingsTitle}</h1>

            <div className="card setting">
              <span>{t.language}</span>
              <div className="segmented">
                <button className={lang === "en" ? "on" : ""} onClick={() => setLang("en")}>English</button>
                <button className={lang === "hi" ? "on" : ""} onClick={() => setLang("hi")}>हिन्दी</button>
              </div>
            </div>

            <div className="card setting">
              <span>{t.theme}</span>
              <div className="segmented">
                <button className={themePref === "light" ? "on" : ""} onClick={() => setThemePref("light")}>{t.light}</button>
                <button className={themePref === "dark" ? "on" : ""} onClick={() => setThemePref("dark")}>{t.dark}</button>
                <button className={themePref === "system" ? "on" : ""} onClick={() => setThemePref("system")}>{t.system}</button>
              </div>
            </div>
          </section>
        )}
        {tab === "search" && <SearchTab t={t} />}
      </main>

      <nav className="bottomnav">
        {[
          ["scan", "\u{1F4F7}", t.scan],
          ["search", "\u{1F50D}", t.search],
          ["history", "\u{1F5C2}", t.history],
          ["settings", "\u2699", t.settings],
        ].map(([key, icon, label]) => (
          <button key={key} className={tab === key ? "tab on" : "tab"} onClick={() => setTab(key)}>
            <span className="tab-icon">{icon}</span>
            <span>{label}</span>
          </button>
        ))}
      </nav>
    </div>
  );
}