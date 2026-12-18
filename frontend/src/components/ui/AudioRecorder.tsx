"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "./Button";

export interface AudioRecorderProps {
  /** Auto-stop after this many seconds (Part 2 = 120). */
  maxSeconds?: number;
  disabled?: boolean;
  /** Called once with the finished recording. Upload the blob to Cloud Storage, not the repo. */
  onRecorded: (blob: Blob, durationSec: number) => void;
}

type Status = "idle" | "recording" | "done" | "error";

export function AudioRecorder({ maxSeconds = 120, disabled, onRecorded }: AudioRecorderProps) {
  const [status, setStatus] = useState<Status>("idle");
  const [elapsed, setElapsed] = useState(0);
  const [message, setMessage] = useState("");
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const startedRef = useRef(0);
  const tickRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    return () => {
      if (tickRef.current) clearInterval(tickRef.current);
      recorderRef.current?.stream.getTracks().forEach((t) => t.stop());
    };
  }, []);

  async function start() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      chunksRef.current = [];
      recorder.ondataavailable = (e) => chunksRef.current.push(e.data);
      recorder.onstop = () => {
        stream.getTracks().forEach((t) => t.stop());
        const duration = Math.round((Date.now() - startedRef.current) / 1000);
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || "audio/webm" });
        setStatus("done");
        onRecorded(blob, duration);
      };
      recorderRef.current = recorder;
      startedRef.current = Date.now();
      setElapsed(0);
      recorder.start();
      setStatus("recording");
      tickRef.current = setInterval(() => {
        const secs = Math.round((Date.now() - startedRef.current) / 1000);
        setElapsed(secs);
        if (secs >= maxSeconds) stop();
      }, 500);
    } catch {
      setStatus("error");
      setMessage("Microphone unavailable. Check browser permissions.");
    }
  }

  function stop() {
    if (tickRef.current) clearInterval(tickRef.current);
    if (recorderRef.current?.state === "recording") recorderRef.current.stop();
  }

  return (
    <div className="ui-recorder">
      {status !== "recording" ? (
        <Button onClick={start} disabled={disabled}>
          {status === "done" ? "Record again" : "Start recording"}
        </Button>
      ) : (
        <Button variant="danger" onClick={stop}>
          Stop
        </Button>
      )}
      <span className="ui-recorder__status" role="status">
        {status === "recording" ? `Recording... ${elapsed}s / ${maxSeconds}s` : null}
        {status === "done" ? `Recorded ${elapsed}s` : null}
        {status === "error" ? message : null}
      </span>
    </div>
  );
}
