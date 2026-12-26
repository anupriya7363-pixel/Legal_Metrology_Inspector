import { useState } from "react";

const API = import.meta.env.VITE_API_URL || "https://legal-metrology-inspector-1.onrender.com";

export default function SearchTab({ t }) {
    const [q, setQ] = useState("");
    const [loading, setLoading] = useState(false);
    const [result, setResult] = useState(null);
    const [error, setError] = useState("");

    async function ask() {
        if (!q.trim()) return;
        setLoading(true);
        setError("");
        setResult(null);
        try {
            const res = await fetch(`${API}/ask-search`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({ question: q }),
            });
            if (res.status === 404) {
                setError(t.noMatch);
                return;
            }
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            setResult(await res.json());
        } catch {
            setError(t.searchError);
        } finally {
            setLoading(false);
        }
    }

    return (
        <section className="card">
            <h2>{t.searchTitle}</h2>
            <p>{t.searchDesc}</p>
            <textarea
                rows={3}
                value={q}
                placeholder={t.searchPlaceholder}
                onChange={(e) => setQ(e.target.value)}
                style={{ width: "100%" }}
            />
            <button className="primary wide" onClick={ask} disabled={loading || !q.trim()}>
                {loading ? t.searching : t.searchBtn}
            </button>
            {error && <p role="alert">{error}</p>}
            {result && (
                <div>
                    <p style={{ whiteSpace: "pre-wrap" }}>{result.answer}</p>
                    <p>
                        <strong>{t.sources}:</strong> {result.sources.join(", ")}
                    </p>
                </div>
            )}
        </section>
    );
}