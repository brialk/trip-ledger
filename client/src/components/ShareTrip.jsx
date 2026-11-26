import { useRef, useState } from "react";
import { api } from "../api.js";
import ConfirmButton from "./ConfirmButton.jsx";
import { ErrorMessage } from "./StatusMessage.jsx";

// The "Share trip" button that lives with the other header buttons.
export function ShareButton({ trip, open, onToggle }) {
  return (
    <button className="btn small" aria-expanded={open} onClick={onToggle}>
      {trip.share_token ? "Shared" : "Share trip"}
    </button>
  );
}

// The panel under the header where the owner creates (and turns off) the read-only link.
export function SharePanel({ trip, onChange }) {
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);
  const inputRef = useRef(null);
  const url = trip.share_token ? `${window.location.origin}/shared/${trip.share_token}` : "";

  async function run(fn) {
    setError("");
    try {
      await fn();
      onChange(); // reload the trip so it shows the new share state
    } catch (err) {
      setError(err.message);
    }
  }

  async function copy() {
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      inputRef.current?.select(); // clipboard blocked: select it so Cmd+C works
    }
  }

  return (
    <div className="card share-panel" role="region" aria-label="Share this trip">
      {url ? (
        <>
          <p className="small-text">
            Anyone with this link can see the itinerary. They can't see your budget or
            expenses, and they can't change anything.
          </p>
          <div className="row">
            <input ref={inputRef} readOnly value={url} aria-label="Share link" onFocus={(e) => e.target.select()} />
            <button className="btn small primary" onClick={copy}>{copied ? "Copied!" : "Copy link"}</button>
            <ConfirmButton label="Stop sharing" onConfirm={() => run(() => api.del(`/trips/${trip.id}/share`))}>
              Stop sharing
            </ConfirmButton>
          </div>
        </>
      ) : (
        <>
          <p className="small-text">Create a private link that shows your itinerary (not your budget) to travel companions.</p>
          <div>
            <button className="btn small primary" onClick={() => run(() => api.post(`/trips/${trip.id}/share`))}>
              Create share link
            </button>
          </div>
        </>
      )}
      <ErrorMessage message={error} />
    </div>
  );
}
