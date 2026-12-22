"use client";

import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { useJob, usePersisted } from "@/lib/practiceStore";
import {
  generate,
  openContent,
  submitSession,
  type ListeningContent,
  type M1Skill,
  type ReadingContent,
  type SessionResult,
  type Settings,
} from "@/lib/m1Api";

const message = (e: unknown) => (e instanceof Error ? e.message : "Something went wrong");

/** One practice session: load content, collect answers and times, submit, show the result. */
export function useSession<C extends ReadingContent | ListeningContent>(skill: M1Skill) {
  const params = useSearchParams();
  const contentId = params.get("content");
  const taskId = params.get("task");

  // Saved in this tab, so moving to another page and back keeps the set and the answers.
  const base = `fenzo.${skill}.${contentId ?? "own"}`;
  const [content, setContent, restored] = usePersisted<C | null>(`${base}.content`, null);
  const [answers, setAnswers] = usePersisted<Record<string, string>>(`${base}.answers`, {});
  const [result, setResult] = usePersisted<SessionResult | null>(`${base}.result`, null);
  const [startedAt, setStartedAt] = usePersisted<number>(`${base}.started`, 0);
  const [error, setError] = useState<string | null>(null);

  const times = useRef<Record<string, number>>({});
  const active = useRef<{ id: string; since: number } | null>(null);

  // Generating keeps running if the student opens another page; the set is shown on return.
  const loader = useJob<C>(
    `${base}.load`,
    (loaded) => {
      times.current = {};
      active.current = null;
      setStartedAt(Date.now());
      setAnswers({});
      setResult(null);
      setContent(loaded);
    },
    setError,
  );
  const scorer = useJob<SessionResult>(
    `${base}.submit`,
    (scored) => {
      setResult(scored);
      window.scrollTo({ top: 0 });
    },
    setError, // the answers stay, so the student can press Submit again
  );
  const busy = loader.busy || scorer.busy;
  const { run: runLoad } = loader;

  const load = useCallback(
    (request: () => Promise<ReadingContent | ListeningContent>) => {
      setError(null);
      runLoad(request as () => Promise<C>);
    },
    [runLoad],
  );

  useEffect(() => {
    if (restored && contentId && content?.content_id !== contentId) void load(() => openContent(skill, contentId));
  }, [restored, contentId, content, load, skill]);

  /** Time from now on belongs to this question. */
  const focus = useCallback((id: string | null) => {
    const now = Date.now();
    const last = active.current;
    if (last?.id === id) return;
    if (last) times.current[last.id] = (times.current[last.id] ?? 0) + (now - last.since) / 1000;
    active.current = id ? { id, since: now } : null;
  }, []);

  const submit = useCallback(() => {
    if (!content || scorer.busy) return;
    setError(null);
    focus(null);
    const duration = Math.round((Date.now() - (startedAt || Date.now())) / 1000);
    // Time spent on no question in particular (reading, listening) is shared between all of them.
    const measured = Object.values(times.current).reduce((sum, t) => sum + t, 0);
    const shared = Math.max(0, duration - measured) / content.questions.length;
    const time_sec = Object.fromEntries(
      content.questions.map((q) => [q.id, Math.round(((times.current[q.id] ?? 0) + shared) * 10) / 10]),
    );
    scorer.run(() =>
      submitSession(skill, {
        content_id: content.content_id,
        session_id: content.session_id,
        planned_task_id: taskId ?? content.planned_task_id,
        answers,
        time_sec,
        duration_sec: duration,
      }),
    );
  }, [answers, content, focus, scorer, skill, startedAt, taskId]);

  return {
    content,
    answers,
    result,
    busy,
    error,
    focus,
    submit,
    start: (settings: Settings) => load(() => generate(skill, settings)),
    answer: (id: string, value: string) => setAnswers((all) => ({ ...all, [id]: value })),
    reset: () => {
      setContent(null);
      setResult(null);
      setAnswers({});
    },
  };
}
