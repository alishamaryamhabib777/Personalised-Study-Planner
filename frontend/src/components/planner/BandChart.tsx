"use client";

import { useState, type KeyboardEvent, type PointerEvent } from "react";
import { SkillMark } from "@/components/ui";
import { shortDate, type Skill, type TrajectoryPoint } from "@/lib/plannerApi";

const WIDTH = 320;
const HEIGHT = 150;
const PAD = { left: 26, right: 34, top: 12, bottom: 22 };

interface BandChartProps {
  skill: Skill;
  title: string;
  points: TrajectoryPoint[];
  target: number | null;
}

/** One skill's estimated band after each attempt, against the target line. */
export function BandChart({ skill, title, points, target }: BandChartProps) {
  const [active, setActive] = useState<number | null>(null);

  if (points.length === 0) {
    return (
      <div className="pl-chart" data-skill={skill}>
        <h4>
          <SkillMark skill={skill} /> {title}
        </h4>
        <p className="pl-muted">No attempts yet.</p>
      </div>
    );
  }

  const values = points.map((p) => p.estimate);
  const low = Math.max(0, Math.floor(Math.min(...values, target ?? 9)) - 1);
  const high = 9;
  const plotWidth = WIDTH - PAD.left - PAD.right;
  const plotHeight = HEIGHT - PAD.top - PAD.bottom;
  const x = (i: number) =>
    PAD.left + (points.length === 1 ? plotWidth / 2 : (i / (points.length - 1)) * plotWidth);
  const y = (band: number) => PAD.top + ((high - band) / (high - low)) * plotHeight;
  const ticks = Array.from({ length: high - low + 1 }, (_, i) => low + i).filter(
    (t) => (high - low <= 5 ? true : t % 2 === high % 2),
  );
  const path = points.map((p, i) => `${i ? "L" : "M"}${x(i)},${y(p.estimate)}`).join(" ");
  const last = points.length - 1;

  function nearest(event: PointerEvent<SVGSVGElement>) {
    const box = event.currentTarget.getBoundingClientRect();
    const px = ((event.clientX - box.left) / box.width) * WIDTH;
    let best = 0;
    points.forEach((_, i) => {
      if (Math.abs(x(i) - px) < Math.abs(x(best) - px)) best = i;
    });
    setActive(best);
  }

  function onKey(event: KeyboardEvent<SVGSVGElement>) {
    if (event.key === "ArrowRight") setActive((i) => Math.min(last, (i ?? -1) + 1));
    else if (event.key === "ArrowLeft") setActive((i) => Math.max(0, (i ?? last + 1) - 1));
    else if (event.key === "Escape") setActive(null);
    else return;
    event.preventDefault();
  }

  const latest = points[last].estimate;
  // Both labels sit in the right margin; when they would touch, the target
  // label moves to the side of the line away from the value.
  const valueY = y(latest) + 4;
  let targetY = target === null ? 0 : y(target) + 4;
  if (target !== null && Math.abs(targetY - valueY) < 13) {
    targetY = target >= latest ? valueY - 13 : valueY + 13;
  }
  const summary =
    `${title}: estimated band ${latest.toFixed(1)} after ${points.length} attempt` +
    `${points.length === 1 ? "" : "s"}` +
    (target === null ? "." : `, target ${target.toFixed(1)}.`) +
    " Use the arrow keys to read each attempt.";
  const shown = active === null ? null : points[active];

  return (
    <div className="pl-chart" data-skill={skill}>
      <h4>
        <SkillMark skill={skill} /> {title}
      </h4>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        role="img"
        aria-label={summary}
        tabIndex={0}
        onPointerMove={nearest}
        onPointerLeave={() => setActive(null)}
        onKeyDown={onKey}
        onBlur={() => setActive(null)}
      >
        {ticks.map((t) => (
          <g key={t}>
            <line className="pl-grid" x1={PAD.left} x2={WIDTH - PAD.right} y1={y(t)} y2={y(t)} />
            <text className="pl-axis" x={PAD.left - 6} y={y(t) + 4} textAnchor="end">
              {t}
            </text>
          </g>
        ))}
        {target !== null ? (
          <>
            <line className="pl-target" x1={PAD.left} x2={WIDTH - PAD.right} y1={y(target)} y2={y(target)} />
            <text className="pl-axis" x={WIDTH - PAD.right + 6} y={targetY}>
              Target
            </text>
          </>
        ) : null}
        {shown ? (
          <line className="pl-crosshair" x1={x(active!)} x2={x(active!)} y1={PAD.top} y2={HEIGHT - PAD.bottom} />
        ) : null}
        <path className="pl-line" d={path} />
        {points.map((p, i) => (
          <circle key={i} className="pl-dot" cx={x(i)} cy={y(p.estimate)} r={i === active ? 5.5 : 4} />
        ))}
        <text className="pl-value" x={WIDTH - PAD.right + 6} y={valueY}>
          {latest.toFixed(1)}
        </text>
        <text className="pl-axis" x={PAD.left} y={HEIGHT - 4}>
          {shortDate(points[0].date)}
        </text>
        {last > 0 ? (
          <text className="pl-axis" x={WIDTH - PAD.right} y={HEIGHT - 4} textAnchor="end">
            {shortDate(points[last].date)}
          </text>
        ) : null}
      </svg>
      {shown ? (
        <div
          className="pl-tooltip"
          style={{ left: `${(x(active!) / WIDTH) * 100}%`, top: `${(y(shown.estimate) / HEIGHT) * 100}%` }}
        >
          <strong>{shown.estimate.toFixed(1)}</strong> estimate
          <br />
          {shown.band.toFixed(1)} this attempt · {shortDate(shown.date)}
        </div>
      ) : null}
    </div>
  );
}
