"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export function formatTime(totalSeconds: number): string {
  const s = Math.max(0, Math.ceil(totalSeconds));
  const m = Math.floor(s / 60);
  return `${String(m).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
}

/** Countdown hook. Use directly when you need start/pause control (e.g. Part 2 prep). */
export function useCountdown(seconds: number, onComplete?: () => void) {
  const [remaining, setRemaining] = useState(seconds);
  const [running, setRunning] = useState(false);
  const doneRef = useRef(onComplete);
  doneRef.current = onComplete;

  useEffect(() => {
    if (!running) return;
    const id = setInterval(() => {
      setRemaining((r) => {
        if (r <= 1) {
          clearInterval(id);
          setRunning(false);
          doneRef.current?.();
          return 0;
        }
        return r - 1;
      });
    }, 1000);
    return () => clearInterval(id);
  }, [running]);

  const start = useCallback(() => setRunning(true), []);
  const pause = useCallback(() => setRunning(false), []);
  const reset = useCallback(() => {
    setRunning(false);
    setRemaining(seconds);
  }, [seconds]);

  return { remaining, running, start, pause, reset };
}

export interface TimerProps {
  seconds: number;
  label?: string;
  autoStart?: boolean;
  onComplete?: () => void;
}

export function Timer({ seconds, label, autoStart = false, onComplete }: TimerProps) {
  const { remaining, start } = useCountdown(seconds, onComplete);
  useEffect(() => {
    if (autoStart) start();
  }, [autoStart, start]);
  const low = remaining <= 10;
  return (
    <div className={`ui-timer${low ? " ui-timer--low" : ""}`} role="timer" aria-live="off">
      {label ? <span className="ui-timer__label">{label}</span> : null}
      {formatTime(remaining)}
    </div>
  );
}
