import { BandScore } from "./BandScore";

/** Criterion codes agreed in the contract (draft). Speaking: fc/lr/gra/pr. Writing: tr/cc/lr/gra. */
export const CRITERION_LABELS: Record<string, string> = {
  fc: "Fluency and Coherence",
  lr: "Lexical Resource",
  gra: "Grammatical Range and Accuracy",
  pr: "Pronunciation",
  tr: "Task Response / Achievement",
  cc: "Coherence and Cohesion",
};

export interface CriteriaBreakdownProps {
  criteria: Record<string, number>;
}

export function CriteriaBreakdown({ criteria }: CriteriaBreakdownProps) {
  return (
    <div className="ui-criteria">
      {Object.entries(criteria).map(([code, band]) => (
        <BandScore key={code} band={band} label={CRITERION_LABELS[code] ?? code} />
      ))}
    </div>
  );
}
