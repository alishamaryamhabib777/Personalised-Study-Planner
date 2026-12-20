// M4 Study Planner API. Owner: Tahreem. See docs/integration-contract.md.
import { apiFetch, readJson } from "@/lib/auth";

export type Skill = "reading" | "listening" | "writing" | "speaking";
export const SKILLS: Skill[] = ["reading", "listening", "writing", "speaking"];

export interface Goal {
  module_type: "academic" | "general_training";
  target_overall: number;
  skill_targets: Partial<Record<Skill, number>>;
  exam_date: string; // YYYY-MM-DD
  minutes_per_day: number;
  days_off: number[]; // 0 = Monday ... 6 = Sunday
}

export interface PlanTask {
  id: string;
  date: string;
  task_type: "diagnostic" | "practice" | "drill" | "review";
  skill: Skill;
  sub_skill: string | null;
  title: string;
  minutes: number;
  status: "pending" | "done" | "missed" | "dropped";
  reason: string;
  settings: Record<string, unknown>;
  content_id: string | null;
  moved_from: string | null;
}

export interface PlanDay {
  date: string;
  day_off: boolean;
  tasks: PlanTask[];
}

export interface Plan {
  today: string;
  exam_date: string;
  minutes_per_day: number;
  days: PlanDay[];
}

export interface TrajectoryPoint {
  date: string;
  band: number; // the attempt's own band
  estimate: number; // the skill estimate after the attempt
}

export interface SkillPrediction {
  current: number;
  projected: number; // estimated band on the exam date
  target: number;
  chance_text: string;
}

export type Prediction =
  | { available: false; reason: string }
  | {
      available: true;
      chance: number;
      chance_text: string; // "about 40%", "over 95%", "under 5%"
      label: "likely" | "possible" | "unlikely";
      skills: Record<Skill, SkillPrediction>;
      focus: Skill | null; // the skill least likely to reach its target
    };

export interface Progress {
  note: string;
  overall: number | null;
  target_overall: number | null;
  targets: Record<Skill, number> | null;
  exam_date: string | null;
  trajectory: Record<Skill, TrajectoryPoint[]>;
  criteria: Record<"writing" | "speaking", Record<string, number>>;
  prediction: Prediction;
}

/** The goal, or null for a student who has not set one yet. */
export async function getGoal(): Promise<Goal | null> {
  const res = await apiFetch("/api/onboarding");
  if (res.status === 404) return null;
  return readJson<Goal>(res);
}

export async function saveGoal(goal: Goal): Promise<void> {
  const res = await apiFetch("/api/onboarding", { method: "POST", body: JSON.stringify(goal) });
  await readJson(res);
}

/** The plan from today, or null for a student who has not set a goal yet. */
export async function getPlan(days = 14): Promise<Plan | null> {
  const res = await apiFetch(`/api/planner/plan?days=${days}`);
  if (res.status === 404) return null;
  return readJson<Plan>(res);
}

export async function getProgress(): Promise<Progress> {
  return readJson<Progress>(await apiFetch("/api/progress"));
}

/** Skills whose practice pages exist. Writing joins when M2 is ready. */
const PAGES: Partial<Record<Skill, string>> = {
  reading: "/reading",
  listening: "/listening",
  speaking: "/speaking",
};

/** Where the Start button goes, or null if that skill has no page yet. */
export function startLink(task: PlanTask): string | null {
  const page = PAGES[task.skill];
  if (!page) return null;
  const query = new URLSearchParams({ task: task.id });
  if (task.content_id) query.set("content", task.content_id);
  return `${page}?${query}`;
}

export const SKILL_NAMES: Record<Skill, string> = {
  reading: "Reading",
  listening: "Listening",
  writing: "Writing",
  speaking: "Speaking",
};

export const WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];

/** "Mon 8 Feb" for a YYYY-MM-DD date, without time-zone shifts. */
export function shortDate(iso: string): string {
  const [year, month, day] = iso.split("-").map(Number);
  return new Date(Date.UTC(year, month - 1, day)).toLocaleDateString("en-GB", {
    weekday: "short",
    day: "numeric",
    month: "short",
    timeZone: "UTC",
  });
}

export function daysBetween(fromIso: string, toIso: string): number {
  return Math.round((Date.parse(toIso) - Date.parse(fromIso)) / 86_400_000);
}
