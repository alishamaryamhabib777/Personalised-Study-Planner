"use client";

import { useCallback, useEffect, useState } from "react";
import { Button, Card } from "@/components/ui";
import { getUsage, type ServiceUsage, type Usage } from "@/lib/usageApi";
import "./usage.css";

const LOW = 0.8; // warn when this share of the limit is used
const LONGEST_RECORDING_SEC = 305; // the server reserves this much for each recording

interface ServiceText {
  title: string;
  unit: string;
  format: (amount: number) => string;
  /** The server refuses a call that needs more than is left. */
  needed: number;
  whenStopped: string;
}

const count = new Intl.NumberFormat("en");
const minutes = new Intl.NumberFormat("en", { maximumFractionDigits: 1 });

const SERVICES: Record<keyof Usage["services"], ServiceText> = {
  stt: {
    title: "Speaking: turning recordings into text",
    unit: "minutes",
    format: (seconds) => minutes.format(seconds / 60),
    needed: LONGEST_RECORDING_SEC,
    whenStopped: "students type their answers.",
  },
  tts: {
    title: "Listening: recorded voices",
    unit: "characters",
    format: (characters) => count.format(characters),
    needed: 1,
    whenStopped: "the browser reads the script aloud.",
  },
};

type StatusName = "off" | "stopped" | "low" | "ok";

const ICONS: Record<StatusName, string> = {
  off: "M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16z",
  stopped: "M7 7l10 10M17 7L7 17",
  low: "M12 5v9M12 18.5v.5",
  ok: "M5 12.5l4.5 4.5L19 7.5",
};

function StatusIcon({ name }: { name: StatusName }) {
  return (
    <svg className="usage-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={3} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={ICONS[name]} />
    </svg>
  );
}

function status(service: ServiceUsage, needed: number): { name: StatusName; label: string } {
  if (!service.enabled) return { name: "off", label: "Turned off" };
  if (service.limit - service.used < needed) return { name: "stopped", label: "Stopped until the reset" };
  if (service.used >= service.limit * LOW) return { name: "low", label: "Running low" };
  return { name: "ok", label: "Working" };
}

function Meter({ service, text }: { service: ServiceUsage; text: ServiceText }) {
  const { name, label } = status(service, text.needed);
  const left = Math.max(service.limit - service.used, 0);
  const percent = Math.min((service.used / service.limit) * 100, 100);
  const summary = `${text.format(service.used)} of ${text.format(service.limit)} ${text.unit} used`;
  return (
    <Card title={text.title}>
      <p className="usage-left">
        <strong>{text.format(left)}</strong> {text.unit} left
      </p>
      <div
        className={`usage-meter usage-meter--${name}`}
        role="meter"
        aria-label={text.title}
        aria-valuemin={0}
        aria-valuemax={service.limit}
        aria-valuenow={Math.min(service.used, service.limit)}
        aria-valuetext={summary}
      >
        <span style={{ width: `${percent}%` }} />
      </div>
      <div className="usage-row">
        <span>
          {summary} ({percent > 0 && percent < 1 ? "under 1" : Math.round(percent)}%)
        </span>
        <span className={`usage-status usage-status--${name}`}>
          <StatusIcon name={name} /> {label}
        </span>
      </div>
      <p className="usage-note">
        Google gives {text.format(service.free)} free {text.unit} a month. The app stops before that, and then{" "}
        {text.whenStopped}
      </p>
    </Card>
  );
}

export function UsageView() {
  const [usage, setUsage] = useState<Usage | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      setUsage(await getUsage());
      setError("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load the usage");
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <div className="usage">
      <h1>Free usage left</h1>
      {error ? <p role="alert">{error}</p> : null}
      {usage ? (
        <>
          <p>
            Shared by everyone using the app. Starts again on{" "}
            {new Date(`${usage.resets_on}T00:00`).toLocaleDateString("en-GB", { day: "numeric", month: "long" })}.
          </p>
          <Meter service={usage.services.stt} text={SERVICES.stt} />
          <Meter service={usage.services.tts} text={SERVICES.tts} />
          <Button variant="secondary" size="sm" onClick={() => void load()}>
            Refresh
          </Button>
        </>
      ) : error ? null : (
        <p role="status">Loading…</p>
      )}
    </div>
  );
}
