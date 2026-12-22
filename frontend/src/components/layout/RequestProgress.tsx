"use client";

import { useEffect, useState, useSyncExternalStore } from "react";
import { busySince, onPendingChange, pendingRequests } from "@/lib/auth";

const SHOW_AFTER_MS = 500;
const SLOW_AFTER_MS = 4000;

/**
 * A bar under the nav while the server is working. Generating with AI can take a minute or two
 * and its real progress is unknown, so the bar fills towards 90% and completes on the reply.
 */
export function RequestProgress() {
  const busy = useSyncExternalStore(onPendingChange, () => pendingRequests() > 0, () => false);
  const [elapsed, setElapsed] = useState(0);
  const [done, setDone] = useState(false);

  useEffect(() => {
    if (!busy) {
      setDone(true);
      const hide = setTimeout(() => {
        setDone(false);
        setElapsed(0);
      }, 400);
      return () => clearTimeout(hide);
    }
    setDone(false);
    // Count from when the work began, not from when this page opened.
    const start = busySince() || Date.now();
    setElapsed(Date.now() - start);
    const tick = setInterval(() => setElapsed(Date.now() - start), 200);
    return () => clearInterval(tick);
  }, [busy]);

  const visible = (busy && elapsed >= SHOW_AFTER_MS) || (done && elapsed >= SHOW_AFTER_MS);
  if (!visible) return null;

  // Eases towards 90%: about half way after 20 s, about 80% after a minute.
  const percent = done ? 100 : Math.round(90 * (1 - Math.exp(-elapsed / 30000)));
  const seconds = Math.round(elapsed / 1000);

  return (
    <div className="ui-progress" role="status" aria-live="polite">
      <div className="ui-progress__track">
        <div className="ui-progress__fill" style={{ width: `${Math.max(percent, 4)}%` }} />
      </div>
      {busy && elapsed >= SLOW_AFTER_MS ? (
        <p className="ui-progress__note">
          Working on it… {seconds} s. New AI practice can take up to two minutes.
        </p>
      ) : (
        <span className="ui-visually-hidden">Loading</span>
      )}
    </div>
  );
}
