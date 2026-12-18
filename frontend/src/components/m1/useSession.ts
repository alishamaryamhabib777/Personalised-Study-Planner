"use client";

import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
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

  const [content, setContent] = useState<C | null>(null);
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [result, setResult] = useState<SessionResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const startedAt = useRef(0);
  const times = useRef<Record<string, number>>({});
  const active = useRef<{ id: string; since: number } | null>(null);
  const submitting = useRef(false);

  const load = useCallback(async (request: () => Promise<ReadingContent | ListeningContent>) => {
    setBusy(true);
    setError(null);
    try {
      const loaded = (await request()) as C;
      times.current = {};
      active.current = null;
      startedAt.current = Date.now();
      setAnswers({});
      setResult(null);
      setContent(loaded);
    } catch (e) {
      setError(message(e));
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    if (contentId) void load(() => openContent(skill, contentId));
  }, [contentId, load, skill]);

  /** Time from now on belongs to this question. */
  const focus = useCallback((id: string | null) => {
    const now = Date.now();
    const last = active.current;
    if (last?.id === id) return;
    if (last) times.current[last.id] = (times.current[last.id] ?? 0) + (now - last.since) / 1000;
    active.current = id ? { id, since: now } : null;
  }, []);

  const submit = useCallback(async () => {
    if (!content || submitting.current) return;
    submitting.current = true;
    setBusy(true);
    setError(null);
    focus(null);
    const duration = Math.round((Date.now() - startedAt.current) / 1000);
    // Time spent on no question in particular (reading, listening) is shared between all of them.
    const measured = Object.values(times.current).reduce((sum, t) => sum + t, 0);
    const shared = Math.max(0, duration - measured) / content.questions.length;
    const time_sec = Object.fromEntries(
      content.questions.map((q) => [q.id, Math.round(((times.current[q.id] ?? 0) + shared) * 10) / 10]),
    );
    try {
      setResult(
        await submitSession(skill, {
          content_id: content.content_id,
          session_id: content.session_id,
          planned_task_id: taskId ?? content.planned_task_id,
          answers,
          time_sec,
          duration_sec: duration,
        }),
      );
      window.scrollTo({ top: 0 });
    } catch (e) {
      setError(message(e)); // the answers stay, so the student can press Submit again
    } finally {
      submitting.current = false;
      setBusy(false);
    }
  }, [answers, content, focus, skill, taskId]);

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
    },
  };
}
