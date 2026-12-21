"use client";

import "./speaking.css";
import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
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

function PrepView({ step, seconds, onDone }: { step: Step; seconds: number; onDone: () => void }) {
  const voice = useExaminerVoice();
  useEffect(() => {
    voice.speak(`Part 2. ${step.question} You have one minute to prepare.`);
  }, [voice, step.question]);
  return (
    <Card title="Part 2: prepare">
      <p><strong>{step.cue?.topic}</strong></p>
      <p>You should say:</p>
      <ul>{step.cue?.points.map((p) => <li key={p}>{p}</li>)}</ul>
      <Timer seconds={seconds} label="Preparation time" autoStart onComplete={onDone} />
      <TextArea label="Notes (not marked)" rows={4} />
      <Button onClick={onDone}>Start speaking now</Button>
    </Card>
  );
}

function AnswerStep({ step, onAnswered }: { step: Step; onAnswered: (a: Answer) => void }) {
  const voice = useExaminerVoice();
  const [busy, setBusy] = useState(false);
  const [typing, setTyping] = useState(false);
  const [typed, setTyped] = useState("");
  const [duration, setDuration] = useState(0);
  const [error, setError] = useState("");

  useEffect(() => {
    if (step.part !== 2) voice.speak(step.question);
  }, [voice, step.part, step.question]);

  async function handleRecorded(blob: Blob, secs: number) {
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
    <Card title={`Part ${step.part}`}>
      <p><strong>{step.question}</strong></p>
      {step.cue ? <ul>{step.cue.points.map((p) => <li key={p}>{p}</li>)}</ul> : null}
      <Button variant="ghost" size="sm" onClick={() => voice.speak(step.question)}>
        Hear the question again
      </Button>
      {!typing ? (
        <>
          <AudioRecorder maxSeconds={step.maxSeconds} disabled={busy} onRecorded={handleRecorded} />
          {busy ? <p role="status">Transcribing...</p> : null}
          <Button variant="ghost" size="sm" onClick={() => setTyping(true)}>
            Type my answer instead
          </Button>
        </>
      ) : (
        <>
          <p><small>Speech-to-text is not available, so type what you would say (timing-based scoring is skipped).</small></p>
          <TextArea label="Your answer" value={typed} onChange={(e) => setTyped(e.target.value)} rows={5} />
          <Button disabled={!typed.trim()} onClick={() => onAnswered({ text: typed.trim(), words: null, durationSec: duration })}>
            Submit answer
          </Button>
        </>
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
  const [session, setSession] = useState<GeneratedSession | null>(null);
  const [idx, setIdx] = useState(0);
  const [prepDone, setPrepDone] = useState(false);
  const [answers, setAnswers] = useState<Answer[]>([]);
  const [result, setResult] = useState<SubmitResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const steps = useMemo(() => (session ? buildSteps(session) : []), [session]);

  async function start() {
    setBusy(true);
    setError("");
    try {
      setSession(await (contentId ? openSession(contentId) : generateSession({})));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not start the exam");
    } finally {
      setBusy(false);
    }
  }

  async function finish(all: Answer[]) {
    if (!session) return;
    setBusy(true);
    setError("");
    try {
      setResult(await submitSpeaking(buildPayload(session, taskId, all)));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not score your answers");
    } finally {
      setBusy(false);
    }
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

  if (result) return <Results result={result} />;

  if (!session) {
    return (
      <Card title="IELTS Speaking simulator" className="ui-card--narrow">
        <p>Three parts: short questions, a cue card (1 minute to prepare, up to 2 minutes to speak), then a discussion. Allow your microphone when asked.</p>
        <Button onClick={start} loading={busy}>Start exam</Button>
        {error ? <p role="alert" className="ui-alert">{error}</p> : null}
      </Card>
    );
  }

  if (busy) {
    return <p role="status">Scoring your answers...</p>;
  }

  const step = steps[idx];
  const last = answers.at(-1);
  return (
    <div className="ui-stack">
      <p className="sp-progress">
        Question {idx + 1} of {steps.length}
        <span className="sp-progress__bar" aria-hidden="true">
          <span style={{ width: `${((idx + 1) / steps.length) * 100}%` }} />
        </span>
      </p>
      {step.part === 2 && !prepDone ? (
        <PrepView key={`prep-${idx}`} step={step} seconds={session.part2.prep_seconds} onDone={() => setPrepDone(true)} />
      ) : (
        <AnswerStep key={`ans-${idx}`} step={step} onAnswered={handleAnswered} />
      )}
      {last ? (
        <Card title={last.words ? "What we heard in your last answer" : "Your last answer"}>
          <p>{last.text || "No words were recognised."}</p>
          {last.words ? <p><small>{last.words.length} words in {Math.round(last.durationSec)} seconds</small></p> : null}
          {answers.length < steps.length ? (
            <>
              <Button variant="secondary" size="sm" onClick={() => void finish(answers)}>
                Finish now and see my score
              </Button>
              <p><small>You have answered {answers.length} of {steps.length}. Fewer answers give a less reliable band.</small></p>
            </>
          ) : null}
        </Card>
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
