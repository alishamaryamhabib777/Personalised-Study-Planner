import type { CSSProperties } from "react";
import { Card, SkillMark } from "@/components/ui";
import { SKILLS, SKILL_NAMES, shortDate, type Progress } from "@/lib/plannerApi";

// Lanes start at band 3 so the differences that matter stay visible.
const LOW = 3;
const HIGH = 9;
const TICKS = [3, 4, 5, 6, 7, 8, 9];

function position(band: number): number {
  return Math.min(Math.max((band - LOW) / (HIGH - LOW), 0), 1) * 100;
}

/** Each skill's current estimate as a lane running towards its target line. */
export function ResultsBoard({ progress }: { progress: Progress }) {
  return (
    <Card title="Where each skill stands" className="pl-board">
      <div className="pl-lane pl-lane--scale" aria-hidden="true">
        <span />
        <div className="pl-board__scale">
          {TICKS.map((t) => (
            <span key={t} style={{ left: `${position(t)}%` }}>
              {t}
            </span>
          ))}
        </div>
        <span />
      </div>
      <ul className="pl-lanes">
        {SKILLS.map((skill, i) => {
          const points = progress.trajectory[skill];
          const last = points.at(-1);
          const target = progress.targets?.[skill] ?? null;
          const style = { "--i": i } as CSSProperties;
          return (
            <li key={skill} className="pl-lane" data-skill={skill} style={style}>
              <div className="pl-lane__name">
                <SkillMark skill={skill} />
                <div>
                  <strong>{SKILL_NAMES[skill]}</strong>
                  <span className="pl-lane__evidence">
                    {last
                      ? `${points.length} attempt${points.length === 1 ? "" : "s"}, last on ${shortDate(last.date)}`
                      : "No attempts yet"}
                  </span>
                </div>
              </div>
              <div className="pl-lane__track" aria-hidden="true">
                {last ? <span className="pl-lane__fill" style={{ width: `${position(last.estimate)}%` }} /> : null}
                {target !== null ? <span className="pl-lane__target" style={{ left: `${position(target)}%` }} /> : null}
              </div>
              <div className="pl-lane__result">
                {last ? <span className="pl-lane__num">{last.estimate.toFixed(1)}</span> : null}
                {target !== null ? <span className="pl-lane__of">target {target.toFixed(1)}</span> : null}
              </div>
            </li>
          );
        })}
      </ul>
    </Card>
  );
}
