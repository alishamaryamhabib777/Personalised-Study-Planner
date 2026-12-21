import { Card } from "@/components/ui";
import { SKILLS, SKILL_NAMES, shortDate, type Prediction } from "@/lib/plannerApi";

const LABELS = { likely: "Likely", possible: "Possible", unlikely: "Unlikely" } as const;

interface PredictionCardProps {
  prediction: Prediction;
  targetOverall: number | null;
  examDate: string;
}

/** FR-30: the chance of reaching the target band by the exam date. */
export function PredictionCard({ prediction, targetOverall, examDate }: PredictionCardProps) {
  if (!prediction.available) {
    return (
      <Card title="Chance of reaching your target">
        <p className="pl-muted">{prediction.reason}</p>
      </Card>
    );
  }
  const text = prediction.chance_text;
  return (
    <Card title="Chance of reaching your target">
      <div className="pl-chance">
        <span className="pl-chance__value ui-num">{text.replace(/^about /, "")}</span>
        <span className={`pl-tag pl-tag--${prediction.label}`}>{LABELS[prediction.label]}</span>
      </div>
      <p>
        {text.charAt(0).toUpperCase() + text.slice(1)} chance of reaching{" "}
        {targetOverall?.toFixed(1)} overall by {shortDate(examDate)}, if you keep improving at your
        current pace.
        {prediction.focus ? ` ${SKILL_NAMES[prediction.focus]} is the furthest from its target.` : ""}
      </p>
      <table className="pl-table">
        <thead>
          <tr>
            <th>Skill</th>
            <th>Now</th>
            <th>By the exam</th>
            <th>Target</th>
            <th>Chance</th>
          </tr>
        </thead>
        <tbody>
          {SKILLS.map((skill) => {
            const s = prediction.skills[skill];
            return (
              <tr key={skill}>
                <td>{SKILL_NAMES[skill]}</td>
                <td>{s.current.toFixed(1)}</td>
                <td>{s.projected.toFixed(1)}</td>
                <td>{s.target.toFixed(1)}</td>
                <td>{s.chance_text}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="pl-muted">
        A rough guide from your practice results so far, not a promise. It gets more accurate as
        you do more practice.
      </p>
    </Card>
  );
}
