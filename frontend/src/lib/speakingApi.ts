// API client for the Speaking module. Owner: Bisma Adil.
import { apiFetch, readJson } from "./auth";

export interface Word {
  word: string;
  start: number | null;
  end: number | null;
  confidence: number | null;
}

export interface GeneratedSession {
  content_id: string;
  module_type: string;
  planned_task_id: string | null;
  session_id: string;
  part1: { topic: string; questions: string[] };
  part2: {
    cue_card: { topic: string; points: string[] };
    prep_seconds: number;
    max_speaking_seconds: number;
  };
  part3: { questions: string[] };
}

export interface Mark {
  word: string;
  filler: boolean;
  self_correction: boolean;
  pause_before: boolean;
  low_confidence: boolean;
}

export interface SubmitPayload {
  module_type: string;
  session_id: string;
  duration_sec: number;
  words?: Word[];
  transcript?: string;
  question?: string;
  planned_task_id?: string | null;
}

export interface SubmitResult {
  band: number;
  criteria: Record<string, number>;
  feedback: Record<string, string>;
  error_tags: string[];
  highlighted_transcript: Mark[];
  model_answer: string | null;
  planner: { status?: string };
}

/** Thrown when the server has no speech-to-text provider configured (HTTP 501). */
export class SttUnavailableError extends Error {}

export async function generateSession(settings: Record<string, unknown> = {}): Promise<GeneratedSession> {
  return readJson(await apiFetch("/api/speaking/generate", { method: "POST", body: JSON.stringify(settings) }));
}

/** Open a session made earlier, e.g. overnight for a planned task. */
export async function openSession(contentId: string): Promise<GeneratedSession> {
  return readJson(await apiFetch(`/api/speaking/content/${encodeURIComponent(contentId)}`));
}

export async function transcribeAudio(blob: Blob): Promise<Word[]> {
  const form = new FormData();
  form.append("audio", blob, "answer.webm");
  const res = await apiFetch("/api/speaking/transcribe", { method: "POST", body: form });
  if (res.status === 501) throw new SttUnavailableError("Speech-to-text is not available");
  return (await readJson<{ words: Word[] }>(res)).words;
}

export async function submitSpeaking(payload: SubmitPayload): Promise<SubmitResult> {
  return readJson(await apiFetch("/api/speaking/submit", { method: "POST", body: JSON.stringify(payload) }));
}
