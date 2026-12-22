"use client";

// Keeps practice going while the student moves between pages.
//
// - useJob: a slow request (generating or scoring) keeps running after the page is left.
//   Its result waits here until that page is opened again, which then picks it up.
// - usePersisted: page state (the set, answers, essay) is saved in this browser tab, so it is
//   still there after moving to another page or reloading.

import { useCallback, useEffect, useRef, useState } from "react";

type Job = { status: "running" | "done" | "failed"; value?: unknown; error?: string };

const jobs = new Map<string, Job>();
const listeners = new Set<(key: string) => void>();

function settle(key: string, job: Job): void {
  jobs.set(key, job);
  listeners.forEach((listener) => listener(key));
}

const message = (e: unknown) => (e instanceof Error ? e.message : "Something went wrong");

/**
 * Run slow requests that outlive the page. `onDone` gets the result even if it arrived while
 * the student was on another page; `onError` gets the message.
 */
export function useJob<T>(key: string, onDone: (value: T) => void, onError: (message: string) => void) {
  const [busy, setBusy] = useState(() => jobs.get(key)?.status === "running");
  const handlers = useRef({ onDone, onError });
  handlers.current = { onDone, onError };

  const take = useCallback(() => {
    const job = jobs.get(key);
    if (!job || job.status === "running") return;
    jobs.delete(key);
    setBusy(false);
    if (job.status === "done") handlers.current.onDone(job.value as T);
    else handlers.current.onError(job.error ?? "Something went wrong");
  }, [key]);

  useEffect(() => {
    // A job that finished while the page was closed.
    take();
    const listener = (settled: string) => {
      if (settled === key) take();
    };
    listeners.add(listener);
    return () => {
      listeners.delete(listener);
    };
  }, [key, take]);

  const run = useCallback(
    (request: () => Promise<T>) => {
      if (jobs.get(key)?.status === "running") return;
      jobs.set(key, { status: "running" });
      setBusy(true);
      request().then(
        (value) => settle(key, { status: "done", value }),
        (e: unknown) => settle(key, { status: "failed", error: message(e) }),
      );
    },
    [key],
  );

  return { busy, run };
}

function read<T>(key: string, fallback: T): T {
  if (typeof window === "undefined") return fallback;
  try {
    const raw = window.sessionStorage.getItem(key);
    return raw === null ? fallback : (JSON.parse(raw) as T);
  } catch {
    return fallback;
  }
}

/**
 * useState that is saved in this browser tab under `key`. The third value is false until the
 * saved value has been read back.
 */
export function usePersisted<T>(key: string, initial: T) {
  const [value, setValue] = useState<T>(initial);
  const [ready, setReady] = useState(false);

  // Read after the first render, so the server render and the browser agree.
  useEffect(() => {
    setValue(read(key, initial));
    setReady(true);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  useEffect(() => {
    if (!ready) return;
    try {
      if (value === null || value === undefined) window.sessionStorage.removeItem(key);
      else window.sessionStorage.setItem(key, JSON.stringify(value));
    } catch {
      // Storage full or blocked: the page still works, it just will not be restored.
    }
  }, [key, value, ready]);

  return [value, setValue, ready] as const;
}
