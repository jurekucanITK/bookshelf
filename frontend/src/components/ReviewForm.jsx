import { useId, useState } from "react";
import { apiFetch } from "../api.js";
import {
    REVIEW_MAX_LENGTH,
    formatRating,
    reviewCounter,
    reviewErrorMessage,
    reviewPayload,
    toApiRating,
} from "../review.js";

// Zacetni polozaj drsnika, ce ocene se ni
const DEFAULT_RATING = "2.50";

// Ocena in recenzija prebrane knjige (US-08)
export default function ReviewForm({ workId, entry, onChange }) {
    // null = prikaz, sicer vrednosti v obrazcu
    const [draft, setDraft] = useState(null);
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState("");
    const ratingId = useId();
    const counterId = useId();

    const rating = formatRating(entry.rating);
    const hasReview = entry.rating !== null || entry.review !== null;

    function startEditing() {
        setError("");
        setDraft({
            rating: entry.rating ?? DEFAULT_RATING,
            // Obstojeca recenzija brez ocene ostane brez ocene; nova ocena ima privzeto drsnik
            noRating: entry.review !== null && entry.rating === null,
            review: entry.review ?? "",
        });
    }

    async function save(event) {
        event.preventDefault();
        setError("");
        setSaving(true);
        try {
            const updated = await apiFetch(`/reading/${workId}/review`, {
                method: "PUT",
                body: reviewPayload(
                    draft.noRating ? null : toApiRating(draft.rating),
                    draft.review,
                ),
            });
            onChange(updated);
            setDraft(null);
        } catch (err) {
            setError(reviewErrorMessage(err));
        } finally {
            setSaving(false);
        }
    }

    async function remove() {
        if (!window.confirm("Delete your rating and review?")) return;
        setError("");
        setSaving(true);
        try {
            await apiFetch(`/reading/${workId}/review`, { method: "DELETE" });
            onChange({ ...entry, rating: null, review: null });
        } catch (err) {
            setError(reviewErrorMessage(err));
        } finally {
            setSaving(false);
        }
    }

    if (draft) {
        const counter = reviewCounter(draft.review);
        const shown = formatRating(toApiRating(draft.rating));
        return (
            <form
                onSubmit={save}
                className="max-w-md space-y-3 rounded-md border border-line bg-paper p-4">
                <div>
                    <label htmlFor={ratingId} className="text-sm font-medium text-ink-soft">
                        Rating
                    </label>
                    <div className="mt-1 flex items-center gap-3">
                        <input
                            id={ratingId}
                            type="range"
                            min="0"
                            max="5"
                            step="0.25"
                            value={draft.rating}
                            onChange={(e) => setDraft((d) => ({ ...d, rating: e.target.value }))}
                            disabled={draft.noRating}
                            aria-valuetext={draft.noRating ? "No rating" : `${shown} out of 5`}
                            className="w-full accent-accent disabled:opacity-40"
                        />
                        <span
                            className={`w-20 shrink-0 text-right text-sm ${draft.noRating ? "text-muted" : ""}`}>
                            {draft.noRating ? (
                                "–"
                            ) : (
                                <>
                                    <span className="text-accent">★</span> {shown} / 5
                                </>
                            )}
                        </span>
                    </div>
                    <label className="mt-1 inline-flex items-center gap-2 text-sm text-ink-soft">
                        <input
                            type="checkbox"
                            checked={draft.noRating}
                            onChange={(e) =>
                                setDraft((d) => ({ ...d, noRating: e.target.checked }))
                            }
                            className="accent-accent"
                        />
                        No rating
                    </label>
                </div>
                <label className="block">
                    <span className="text-sm font-medium text-ink-soft">
                        Review (optional)
                    </span>
                    <textarea
                        value={draft.review}
                        onChange={(e) => setDraft((d) => ({ ...d, review: e.target.value }))}
                        rows={5}
                        aria-describedby={counterId}
                        className="mt-1 w-full rounded-md border border-line-strong bg-paper px-3 py-2 focus:border-accent focus:outline-none"
                    />
                </label>
                <p
                    id={counterId}
                    className={`text-right text-xs ${counter.tooLong ? "text-red-700" : "text-muted"}`}>
                    {counter.used} / {REVIEW_MAX_LENGTH}
                </p>
                {error && <p className="text-sm text-red-700">{error}</p>}
                <div className="flex justify-end gap-3">
                    <button
                        type="button"
                        onClick={() => setDraft(null)}
                        disabled={saving}
                        className="text-sm text-muted underline hover:text-ink disabled:opacity-50">
                        Cancel
                    </button>
                    <button
                        type="submit"
                        disabled={saving || counter.tooLong}
                        className="rounded-md bg-accent px-5 py-2 font-medium text-white hover:bg-accent-dark disabled:opacity-50">
                        {saving ? "Saving..." : "Save"}
                    </button>
                </div>
            </form>
        );
    }

    return (
        <div className="max-w-md space-y-1 text-sm">
            <p className="font-medium text-ink-soft">Your rating and review</p>
            {hasReview ? (
                <>
                    {rating !== null && (
                        <p aria-label={`Rating ${rating} out of 5`}>
                            <span className="text-accent">★</span> {rating} / 5
                        </p>
                    )}
                    {entry.review && (
                        <p className="whitespace-pre-line text-ink">{entry.review}</p>
                    )}
                    <span className="flex gap-3">
                        <button
                            type="button"
                            onClick={startEditing}
                            disabled={saving}
                            className="text-accent underline disabled:opacity-50">
                            Edit
                        </button>
                        <button
                            type="button"
                            onClick={remove}
                            disabled={saving}
                            className="text-muted underline hover:text-red-700 disabled:opacity-50">
                            Delete
                        </button>
                    </span>
                </>
            ) : (
                <button
                    type="button"
                    onClick={startEditing}
                    className="text-accent underline">
                    Rate and review
                </button>
            )}
            {error && <p className="text-red-700">{error}</p>}
        </div>
    );
}
