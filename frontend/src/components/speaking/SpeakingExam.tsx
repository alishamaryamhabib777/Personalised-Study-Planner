"use client";

import "./speaking.css";
import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { useJob, usePersisted } from "@/lib/practiceStore";
import { AudioRecorder, BandScore, Button, Card, CriteriaBreakdown, TextArea, Timer } from "@/components/ui";
import {
  SttUnavailableError,
  generateSession,
  openSession,
  submitSpeaking,
  transcribeAudio,
  type GeneratedSession,
  type SubmitPayload,
  type SubmitResult,
  type Word,
} from "@/lib/speakingApi";
import { HighlightedTranscript } from "./HighlightedTranscript";
import { useExaminerVoice } from "./useExaminerVoice";

interface Step {
  part: 1 | 2 | 3;
  question: string;
  maxSeconds: number;
  cue?: { topic: string; points: string[] };
}

interface Answer {
  text: string;
  words: Word[] | null; // null = typed fallback, no timestamps
  durationSec: number;
}

function buildSteps(s: GeneratedSession): Step[] {
  return [
    ...s.part1.questions.map((q): Step => ({ part: 1, question: q, maxSeconds: 60 })),
    {
      part: 2,
      question: s.part2.cue_card.topic,
      maxSeconds: s.part2.max_speaking_seconds,
      cue: s.part2.cue_card,
    },
    ...s.part3.questions.map((q): Step => ({ part: 3, question: q, maxSeconds: 90 })),
  ];
}

/** Join answers into one timeline so gaps BETWEEN answers are not counted as long pauses. */
function buildPayload(session: GeneratedSession, taskId: string | null, answers: Answer[]): SubmitPayload {
  const durationSec = answers.reduce((sum, a) => sum + a.durationSec, 0);
  const base = {
    session_id: session.session_id,
    module_type: session.module_type,
    planned_task_id: taskId ?? session.planned_task_id,
    duration_sec: durationSec,
    question: session.part2.cue_card.topic,
  };
  if (!answers.every((a) => a.words && a.words.length > 0)) {
    return { ...base, transcript: answers.map((a) => a.text).join(" ") };
  }
  const combined: Word[] = [];
  let cursor = 0;
  for (const a of answers) {
    const words = a.words ?? [];
    const first = words.find((w) => w.start !== null)?.start ?? 0;
    const shift = cursor + 0.1 - first;
    for (const w of words) {
      const shifted: Word = {
        ...w,
        start: w.start === null ? null : w.start + shift,
        end: w.end === null ? null : w.end + shift,
      };
      combined.push(shifted);
      cursor = Math.max(cursor, shifted.end ?? cursor);
    }
  }
  return { ...base, words: combined };
}

const PART_NAMES = { 1: "Interview", 2: "Long turn", 3: "Discussion" } as const;

function StepHeader({ step, onReplay }: { step: Step; onReplay?: () => void }) {
  return (
    <div className="sp-q">
      <p className="sp-q__part">
        Part {step.part} · {PART_NAMES[step.part]}
      </p>
      <div className="sp-q__row">
        <p className="sp-q__text">{step.question}</p>
        {onReplay ? (
          <Button variant="ghost" size="sm" onClick={onReplay} className="sp-q__replay">
            Hear it again
          </Button>
        ) : null}
      </div>
      {step.cue ? (
        <div className="sp-cue">
          <p className="sp-cue__label">You should say:</p>
          <ul>{step.cue.points.map((p) => <li key={p}>{p}</li>)}</ul>
        </div>
      ) : null}
    </div>
  );
}

function PrepView({ step, seconds, onDone }: { step: Step; seconds: number; onDone: () => void }) {
  const { speak } = useExaminerVoice();
  // Speak once per question; `speak` is stable, so re-renders do not repeat it.
  useEffect(() => {
    speak(`Part 2. ${step.question} You have one minute to prepare.`);
  }, [speak, step.question]);
  return (
    <Card className="sp-card">
      <StepHeader step={step} />
      <div className="sp-prep">
        <Timer seconds={seconds} label="Preparation time" autoStart onComplete={onDone} />
        <TextArea label="Notes (not marked)" rows={4} />
      </div>
      <div className="sp-actions">
        <Button onClick={onDone}>Start speaking now</Button>
      </div>
    </Card>
  );
}

function AnswerStep({ step, onAnswered }: { step: Step; onAnswered: (a: Answer) => void }) {
  const { speak, cancel } = useExaminerVoice();
  const [busy, setBusy] = useState(false);
  const [typing, setTyping] = useState(false);
  const [typed, setTyped] = useState("");
  const [duration, setDuration] = useState(0);
  const [error, setError] = useState("");

  // Speak once per question; `speak` is stable, so the re-render after Stop does not repeat it.
  useEffect(() => {
    if (step.part !== 2) speak(step.question);
  }, [speak, step.part, step.question]);

  async function handleRecorded(blob: Blob, secs: number) {
    cancel();
    setBusy(true);
    setError("");
    setDuration(secs);
    try {
      const words = await transcribeAudio(blob);
      onAnswered({ text: words.map((w) => w.word).join(" "), words, durationSec: secs });
    } catch (e) {
      if (e instanceof SttUnavailableError) setTyping(true);
      else setError(e instanceof Error ? e.message : "Transcription failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card className="sp-card">
      <StepHeader step={step} onReplay={() => speak(step.question)} />
      {!typing ? (
        <div className="sp-answer">
          <AudioRecorder maxSeconds={step.maxSeconds} disabled={busy} onRecorded={handleRecorded} />
          {busy ? <p role="status" className="sp-answer__busy">Turning your answer into text…</p> : null}
          <p className="sp-answer__hint">
            Up to {step.maxSeconds >= 60 ? `${Math.round(step.maxSeconds / 60)} minute${step.maxSeconds >= 120 ? "s" : ""}` : `${step.maxSeconds} seconds`}.{" "}
            <button type="button" className="sp-link" onClick={() => setTyping(true)}>
              Type my answer instead
            </button>
          </p>
        </div>
      ) : (
        <div className="sp-answer sp-answer--typed">
          <TextArea label="Your answer" value={typed} onChange={(e) => setTyped(e.target.value)} rows={5} />
          <p className="sp-answer__hint">Typed answers skip the timing-based fluency measures.</p>
          <div className="sp-actions">
            <Button variant="ghost" onClick={() => setTyping(false)}>
              Record instead
            </Button>
            <Button disabled={!typed.trim()} onClick={() => onAnswered({ text: typed.trim(), words: null, durationSec: duration })}>
              Submit answer
            </Button>
          </div>
        </div>
      )}
      {error ? <p role="alert" className="ui-alert">{error}</p> : null}
    </Card>
  );
}

function Results({ result }: { result: SubmitResult }) {
  return (
    <div className="ui-stack">
      <Card title="Your Speaking band (estimate)">
        <BandScore band={result.band} label="Overall" />
        <div className="ui-gap-top">
          <CriteriaBreakdown criteria={result.criteria} />
        </div>
      </Card>
      <Card title="Feedback">
        <ul>{Object.entries(result.feedback).map(([k, v]) => <li key={k}>{v}</li>)}</ul>
      </Card>
      <Card title="Your transcript">
        <HighlightedTranscript marks={result.highlighted_transcript} />
      </Card>
      {result.model_answer ? (
        <Card title="Band 8 model answer (Part 2 question)">
          <p>{result.model_answer}</p>
        </Card>
      ) : null}
      <small className="ui-note">Sent to your study planner: {result.planner.status ?? "unknown"}</small>
    </div>
  );
}

/** Open a planned task with /speaking?content=<content_id>&task=<plan task id> */
export function SpeakingExam() {
  const params = useSearchParams();
  const contentId = params.get("content");
  const taskId = params.get("task");
  // Saved in this tab, so moving to another page and back keeps the exam where it was.
  const base = `fenzo.speaking.${contentId ?? "own"}`;
  const [session, setSession] = usePersisted<GeneratedSession | null>(`${base}.session`, null);
  const [idx, setIdx] = usePersisted(`${base}.index`, 0);
  const [prepDone, setPrepDone] = useState(false);
  const [answers, setAnswers] = usePersisted<Answer[]>(`${base}.answers`, []);
  const [result, setResult] = usePersisted<SubmitResult | null>(`${base}.result`, null);
  const [error, setError] = useState("");

  // Starting and scoring keep running if the student opens another page.
  const starter = useJob<GeneratedSession>(
    `${base}.start`,
    (made) => {
      setIdx(0);
      setAnswers([]);
      setResult(null);
      setSession(made);
    },
    setError,
  );
  const scorer = useJob<SubmitResult>(`${base}.submit`, setResult, setError);
  const busy = starter.busy || scorer.busy;

  const steps = useMemo(() => (session ? buildSteps(session) : []), [session]);

  function start() {
    setError("");
    starter.run(() => (contentId ? openSession(contentId) : generateSession({})));
  }

  function finish(all: Answer[]) {
    if (!session) return;
    setError("");
    scorer.run(() => submitSpeaking(buildPayload(session, taskId, all)));
  }

  function handleAnswered(a: Answer) {
    const next = [...answers, a];
    setAnswers(next);
    if (idx + 1 < steps.length) {
      setIdx(idx + 1);
      setPrepDone(false);
    } else {
      void finish(next);
    }
  }

  if (result) {
    return (
      <div className="ui-stack">
        <Results result={result} />
        <Button
          className="ui-self-start"
          onClick={() => {
            setResult(null);
            setSession(null);
            setAnswers([]);
            setIdx(0);
          }}
        >
          Take another test
        </Button>
      </div>
    );
  }

  if (!session) {
    return (
      <Card title="IELTS Speaking simulator" className="ui-card--narrow">
        <p>Three parts: short questions, a cue card (1 minute to prepare, up to 2 minutes to speak), then a discussion. Allow your microphone when asked.</p>
        <Button onClick={start} loading={busy}>
          Start exam
        </Button>
        {error ? <p role="alert" className="ui-alert">{error}</p> : null}
      </Card>
    );
  }

  if (busy) {
    return (
      <Card className="sp-card">
        <p role="status" className="sp-answer__busy">Scoring your answers…</p>
      </Card>
    );
  }

  const step = steps[idx];
  const last = answers.at(-1);
  return (
    <div className="ui-stack sp-exam">
      <div className="sp-top">
        <p className="sp-progress">
          Question {idx + 1} of {steps.length}
          <span className="sp-progress__bar" aria-hidden="true">
            <span style={{ width: `${((idx + 1) / steps.length) * 100}%` }} />
          </span>
        </p>
        <div className="ui-row">
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              if (!window.confirm("Quit this test? Your answers will be thrown away and nothing is scored.")) return;
              setSession(null);
              setAnswers([]);
              setIdx(0);
              setPrepDone(false);
            }}
          >
            Quit test
          </Button>
          {answers.length > 0 && answers.length < steps.length ? (
            <Button variant="secondary" size="sm" onClick={() => void finish(answers)}>
              Finish now
            </Button>
          ) : null}
        </div>
      </div>
      {step.part === 2 && !prepDone ? (
        <PrepView key={`prep-${idx}`} step={step} seconds={session.part2.prep_seconds} onDone={() => setPrepDone(true)} />
      ) : (
        <AnswerStep key={`ans-${idx}`} step={step} onAnswered={handleAnswered} />
      )}
      {last ? (
        <div className="sp-last">
          <p className="sp-last__label">
            {last.words ? "What we heard last time" : "Your last answer"}
            {last.words ? <span> · {last.words.length} words in {Math.round(last.durationSec)} s</span> : null}
          </p>
          <p className="sp-last__text">{last.text || "No words were recognised."}</p>
          {answers.length < steps.length ? (
            <p className="sp-last__note">Finishing early gives a less reliable band ({answers.length} of {steps.length} answered).</p>
          ) : null}
        </div>
      ) : null}
      {error ? (
        <div role="alert">
          <p className="ui-alert">{error}</p>
          <Button onClick={() => void finish(answers)}>Try scoring again</Button>
        </div>
      ) : null}
    </div>
  );
}
