// API client for Reading and Listening. Owner: Syed.
import { apiFetch, readJson } from "./auth";

export type M1Skill = "reading" | "listening";

export interface Question {
  id: string;
  type: string;
  sub_skill: string;
  question: string;
  options?: { key: string; text: string }[];
  max_words?: number;
  row?: string;
  column?: string;
}

interface BaseContent {
  content_id: string;
  session_id: string;
  planned_task_id: string | null;
  title: string;
  notice: string | null;
  questions: Question[];
  instructions: Record<string, string>;
  time_limit_sec: number | null;
}

export interface ReadingContent extends BaseContent {
  paragraphs: { label: string; text: string }[];
}

export type Accent = "british" | "australian" | "north_american";

export interface ListeningContent extends BaseContent {
  section_label: string;
  question_time_sec: number;
  has_audio: boolean;
  /** Only while the server has no text-to-speech: the browser reads this aloud. */
  browser_script?: { speaker: string; text: string; accent: Accent }[];
}

export interface MarkedQuestion extends Question {
  your_answer: string;
  correct: boolean;
  correct_answer: string;
  evidence_sentence: string;
  error_tag: string | null;
  time_sec: number;
  start_sec?: number;
}

export interface SessionResult {
  band: number;
  band_is_estimate: boolean;
  note: string;
  correct: number;
  total: number;
  by_type: Record<string, { correct: number; total: number; avg_time_sec: number }>;
  transcript: { speaker: string; text: string }[] | null;
  questions: MarkedQuestion[];
}

export interface Submission {
  content_id: string;
  session_id: string;
  planned_task_id: string | null;
  answers: Record<string, string>;
  time_sec: Record<string, number>;
  duration_sec: number;
}

export interface Settings {
  module_type?: "academic" | "general_training";
  topic?: string;
  question_types?: string[];
  question_count?: number;
  difficulty?: number;
  timed?: boolean;
  section?: number;
  /** Listening only: about how long the recording is, 30 to 360. */
  audio_seconds?: number;
}

interface ContentBySkill {
  reading: ReadingContent;
  listening: ListeningContent;
}

export async function generate<S extends M1Skill>(skill: S, settings: Settings): Promise<ContentBySkill[S]> {
  const res = await apiFetch(`/api/${skill}/generate`, { method: "POST", body: JSON.stringify(settings) });
  return readJson(res);
}

export async function openContent<S extends M1Skill>(skill: S, contentId: string): Promise<ContentBySkill[S]> {
  return readJson(await apiFetch(`/api/${skill}/content/${encodeURIComponent(contentId)}`));
}

export async function submitSession(skill: M1Skill, body: Submission): Promise<SessionResult> {
  return readJson(await apiFetch(`/api/${skill}/submit`, { method: "POST", body: JSON.stringify(body) }));
}

/** An <audio> tag cannot send the login token, so fetch the recording and play it from memory. */
export async function loadRecording(contentId: string): Promise<string> {
  const res = await apiFetch(`/api/listening/audio/${encodeURIComponent(contentId)}`);
  if (!res.ok) await readJson(res);
  return URL.createObjectURL(await res.blob());
}
