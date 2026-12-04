import { useId, useState } from "react";
import { apiFetch } from "../api.js";
import {
    editionChoices,
    editionLabel,
    isLastPage,
    progressErrorMessage,
    progressPayload,
    progressSummary,
} from "../progress.js";

// Napredek tekocega branja: izdaja in stran (US-09)
export default function ReadingProgress({
    workId,
    session,
    editions,
    workTitle,
    onChange,
    onLastPage,
}) {
    const [mode, setMode] = useState("page");
    const [value, setValue] = useState("");
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState("");
    const editionId = useId();
    const valueId = useId();

    const pageCount = session.edition?.page_count ?? null;
    // Odstotek ima smisel samo pri znanem stevilu strani
    const inputMode = pageCount ? mode : "page";
    const summary = progressSummary(session.current_page, pageCount);
    const choices = editionChoices(editions, session.edition);

    async function send(body) {
        setError("");
        setSaving(true);
        try {
            const updated = await apiFetch(`/reading/${workId}/progress`, {
                method: "PUT",
                body,
            });
            onChange(updated);
            return updated;
        } catch (err) {
            setError(progressErrorMessage(err));
            return null;
        } finally {
            setSaving(false);
        }
    }

    async function changeEdition(event) {
        const next = event.target.value === "" ? null : Number(event.target.value);
        if (
            session.current_page !== null &&
            !window.confirm("Changing the edition clears your current page.")
        ) {
            return;
        }
        setValue("");
        await send({ edition_id: next });
    }

    async function save(event) {
        event.preventDefault();
        const updated = await send(progressPayload(session.edition_id, inputMode, value));
        if (!updated) return;
        setValue("");
        // Ob zadnji strani vprasamo, ali je knjiga prebrana (AC-6)
        const current = updated.sessions.find((s) => s.finished_at === null);
        if (current && isLastPage(current.current_page, current.edition?.page_count)) {
            onLastPage();
        }
    }

    return (
        <div className="max-w-md space-y-3 text-sm">
            <p className="font-medium text-ink-soft">Your progress</p>

            {summary === null ? (
                <p className="text-muted">No page yet</p>
            ) : (
                <div className="space-y-1">
                    <p>
                        {summary.total === null
                            ? `Page ${summary.page}`
                            : `Page ${summary.page} of ${summary.total} · ${summary.percent}% · ${summary.remaining} pages left`}
                    </p>
                    {summary.total !== null && (
                        <div
                            role="progressbar"
                            aria-valuemin={0}
                            aria-valuemax={100}
                            aria-valuenow={summary.percent}
                            aria-label="Reading progress"
                            className="h-1.5 overflow-hidden rounded-full bg-line">
                            <div
                                className="h-full bg-accent"
                                style={{ width: `${Math.min(100, summary.percent)}%` }}
                            />
                        </div>
                    )}
                </div>
            )}

            <div>
                <label htmlFor={editionId} className="font-medium text-ink-soft">
                    Edition
                </label>
                <select
                    id={editionId}
                    value={session.edition_id ?? ""}
                    onChange={changeEdition}
                    disabled={saving}
                    className="mt-1 w-full rounded-md border border-line-strong bg-paper px-3 py-2 focus:border-accent focus:outline-none disabled:opacity-50">
                    <option value="">Edition not selected</option>
                    {choices.map((edition) => (
                        <option key={edition.id} value={edition.id}>
                            {editionLabel(edition, workTitle)}
                        </option>
                    ))}
                </select>
            </div>

            <form onSubmit={save} className="flex flex-wrap items-end gap-3">
                <fieldset className="inline-flex overflow-hidden rounded-md border border-line-strong">
                    <legend className="sr-only">Enter progress as</legend>
                    {[
                        { value: "page", label: "Page" },
                        { value: "percent", label: "%" },
                    ].map((option) => (
                        <button
                            key={option.value}
                            type="button"
                            onClick={() => setMode(option.value)}
                            disabled={option.value === "percent" && !pageCount}
                            aria-pressed={inputMode === option.value}
                            title={
                                option.value === "percent" && !pageCount
                                    ? "The number of pages of this edition is unknown"
                                    : undefined
                            }
                            className={`border-l border-line-strong px-3 py-2 font-medium first:border-l-0 disabled:opacity-40 ${
                                inputMode === option.value
                                    ? "bg-accent text-white"
                                    : "bg-paper text-ink-soft hover:bg-cream"
                            }`}>
                            {option.label}
                        </button>
                    ))}
                </fieldset>
                <label htmlFor={valueId} className="sr-only">
                    {inputMode === "percent" ? "Percent read" : "Current page"}
                </label>
                <input
                    id={valueId}
                    type="number"
                    min="0"
                    max={inputMode === "percent" ? 100 : (pageCount ?? undefined)}
                    step="1"
                    required
                    value={value}
                    onChange={(e) => setValue(e.target.value)}
                    placeholder={inputMode === "percent" ? "0–100" : pageCount ? `0–${pageCount}` : "Page"}
                    className="w-28 rounded-md border border-line-strong bg-paper px-3 py-2 focus:border-accent focus:outline-none"
                />
                <button
                    type="submit"
                    disabled={saving}
                    className="rounded-md bg-accent px-5 py-2 font-medium text-white hover:bg-accent-dark disabled:opacity-50">
                    {saving ? "Saving..." : "Save"}
                </button>
            </form>

            {error && <p className="text-red-700">{error}</p>}
        </div>
    );
}
