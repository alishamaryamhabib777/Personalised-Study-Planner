// How much of the free Google speech allowance is left. Owner: Syed.
import { apiFetch, readJson } from "@/lib/auth";

export interface ServiceUsage {
  enabled: boolean;
  used: number;
  /** Where the app stops. */
  limit: number;
  /** What Google gives each month. */
  free: number;
}

export interface Usage {
  resets_on: string; // YYYY-MM-DD
  services: Record<"tts" | "stt", ServiceUsage>;
}

export async function getUsage(): Promise<Usage> {
  return readJson<Usage>(await apiFetch("/api/usage"));
}
