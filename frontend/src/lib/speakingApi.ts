// API client for the Speaking module. Owner: Bisma Adil.
// Base URL: set NEXT_PUBLIC_API_URL, or leave empty and proxy /api to Flask via next.config rewrites.
const BASE = process.env.NEXT_PUBLIC_API_URL ?? "";

export interface Word {
  word: string;
  start: number | null;
  end: number | null;
  confidence: number | null;
}

export interface GeneratedSession {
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
  user_id: string;
  session_id: string;
  duration_sec: number;
  words?: Word[];
  transcript?: string;
  question?: string;
  planned_task_id?: string;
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

async function readError(res: Response): Promise<string> {
  try {
    const body = (await res.json()) as { error?: string };
    return body.error ?? `Request failed (${res.status})`;
  } catch {
    return `Request failed (${res.status})`;
  }
}

export async function generateSession(settings: Record<string, unknown> = {}): Promise<GeneratedSession> {
  const res = await fetch(`${BASE}/api/speaking/generate`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(settings),
  });
  if (!res.ok) throw new Error(await readError(res));
  return (await res.json()) as GeneratedSession;
}

export async function transcribeAudio(blob: Blob): Promise<Word[]> {
  const form = new FormData();
  form.append("audio", blob, "answer.webm");
  const res = await fetch(`${BASE}/api/speaking/transcribe`, { method: "POST", body: form });
  if (res.status === 501) throw new SttUnavailableError(await readError(res));
  if (!res.ok) throw new Error(await readError(res));
  return ((await res.json()) as { words: Word[] }).words;
}

export async function submitSpeaking(payload: SubmitPayload): Promise<SubmitResult> {
  const res = await fetch(`${BASE}/api/speaking/submit`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(await readError(res));
  return (await res.json()) as SubmitResult;
}
