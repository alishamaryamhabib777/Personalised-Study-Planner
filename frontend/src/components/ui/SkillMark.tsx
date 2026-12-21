export type SkillId = "reading" | "listening" | "writing" | "speaking";

/** One pictogram per skill, drawn on a 24-unit grid with a 2-unit stroke. */
const PATHS: Record<SkillId, string[]> = {
  reading: [
    "M3 5.5c3-1.3 6-1.1 9 1.2V20c-3-2.3-6-2.5-9-1.2z",
    "M21 5.5c-3-1.3-6-1.1-9 1.2V20c3-2.3 6-2.5 9-1.2z",
  ],
  listening: [
    "M4 15v-3a8 8 0 0 1 16 0v3",
    "M4 14h3.5v6.5H5a1 1 0 0 1-1-1z",
    "M20 14h-3.5v6.5H19a1 1 0 0 0 1-1z",
  ],
  writing: ["M15.5 3.5l5 5L9.5 19.5 3.5 20.5l1-6z", "M13 6l5 5"],
  speaking: [
    "M4 6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-6.5L6.5 20v-4H6a2 2 0 0 1-2-2z",
    "M8.5 10h.01M12 10h.01M15.5 10h.01",
  ],
};

export function SkillIcon({ skill }: { skill: SkillId }) {
  return (
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {PATHS[skill].map((d) => (
        <path key={d} d={d} />
      ))}
    </svg>
  );
}

/** The skill's colour tile with its pictogram. Decorative: always pair it with the skill's name. */
export function SkillMark({ skill, className }: { skill: SkillId; className?: string }) {
  return (
    <span className={["ui-mark", className ?? ""].filter(Boolean).join(" ")} data-skill={skill} aria-hidden="true">
      <SkillIcon skill={skill} />
    </span>
  );
}
