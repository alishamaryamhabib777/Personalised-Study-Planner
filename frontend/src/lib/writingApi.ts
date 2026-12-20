import { apiFetch, readJson } from "./auth";

export interface WritingContent {
  content_id: string;
  session_id: string;
  module_type: "academic" | "general_training";
  planned_task_id: string | null;
  task: 1 | 2;
  prompt: string;
  chart?: {
    type: "line" | "bar" | "pie";
    title: string;
    labels: string[];
    series: Array<{ name: string; values: number[] }>;
  };
  chart_image?: string | null;
  essay_type?: string;
}

export interface SentenceFeedback {
  sentence: number;
  category: string;
  comment: string;
}

export interface WritingResult {
  band: number;
  criteria: Record<string, number>;
  word_count: number;
  minimum_words: number;
  under_word_limit: boolean;
  sentence_feedback: SentenceFeedback[];
  paragraph_structure: { paragraphs: number; topic_sentences: number; linking_devices: number };
  repeated_words: string[];
  error_tags: string[];
  model_answer: string | null;
  revision_diff: { added_words: number; removed_words: number; criterion_changes: Record<string, number> } | null;
  planner: { status?: string };
}

export async function generateWriting(settings: Record<string, unknown> = {}): Promise<WritingContent> {
  return readJson(await apiFetch("/api/writing/generate", {
    method: "POST",
    body: JSON.stringify(settings),
  }));
}

export async function openWriting(contentId: string): Promise<WritingContent> {
  return readJson(await apiFetch(`/api/writing/content/${encodeURIComponent(contentId)}`));
}

export async function submitWriting(payload: Record<string, unknown>): Promise<WritingResult> {
  return readJson(await apiFetch("/api/writing/submit", {
    method: "POST",
    body: JSON.stringify(payload),
  }));
}
