"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Card, CriteriaBreakdown } from "@/components/ui";
import {
  SKILLS,
  SKILL_NAMES,
  daysBetween,
  getPlan,
  getProgress,
  shortDate,
  type Plan,
  type Progress,
} from "@/lib/plannerApi";
import { BandChart } from "./BandChart";
import { PlanCalendar } from "./PlanCalendar";
import { PredictionCard } from "./PredictionCard";
import { ResultsBoard } from "./ResultsBoard";
import "./planner.css";
import { TaskList } from "./TaskList";

export function Dashboard() {
  const router = useRouter();
  const [plan, setPlan] = useState<Plan | null>(null);
  const [progress, setProgress] = useState<Progress | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([getPlan(), getProgress()])
      .then(([loadedPlan, loadedProgress]) => {
        if (loadedPlan === null) {
          router.replace("/onboarding");
          return;
        }
        setPlan(loadedPlan);
        setProgress(loadedProgress);
      })
      .catch((e: unknown) => setError(e instanceof Error ? e.message : "Something went wrong"));
  }, [router]);

  if (error) {
    return (
      <p role="alert" className="pl-error">
        Your plan could not be loaded: {error}
      </p>
    );
  }
  if (!plan || !progress) return <p className="pl-muted">Loading your plan…</p>;

  const today = plan.days.find((d) => d.date === plan.today);
  const todayTasks = (today?.tasks ?? []).filter((t) => t.status !== "missed");
  const daysLeft = daysBetween(plan.today, plan.exam_date);
  const rows = SKILLS.flatMap((skill) =>
    progress.trajectory[skill].map((p) => ({ skill, ...p })),
  ).sort((a, b) => a.date.localeCompare(b.date));

  return (
    <div className="pl-page">
      <section className="pl-hero">
        <div className="pl-hero__main">
          <h1>Your study plan</h1>
          <div className="pl-hero__bands">
            <div className="pl-hero__band">
              {progress.overall !== null ? (
                <span className="pl-hero__num">{progress.overall.toFixed(1)}</span>
              ) : (
                <span className="pl-hero__none">Not yet known</span>
              )}
              <span className="pl-hero__label">Estimated overall</span>
            </div>
            {progress.target_overall !== null ? (
              <>
                <svg className="pl-hero__arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={2.5} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                  <path d="M4 12h16M14 6l6 6-6 6" />
                </svg>
                <div className="pl-hero__band pl-hero__band--target">
                  <span className="pl-hero__num">{progress.target_overall.toFixed(1)}</span>
                  <span className="pl-hero__label">Target</span>
                </div>
              </>
            ) : null}
          </div>
          <p className="pl-hero__exam">
            Exam on <strong>{shortDate(plan.exam_date)}</strong>, in{" "}
            <strong>
              {daysLeft} day{daysLeft === 1 ? "" : "s"}
            </strong>
            . <a href="/onboarding">Change my goal</a>
          </p>
          <ResultsBoard progress={progress} />
        </div>
        <Card title="Today" className="pl-today">
          <TaskList tasks={todayTasks} />
        </Card>
      </section>

      <PredictionCard
        prediction={progress.prediction}
        targetOverall={progress.target_overall}
        examDate={plan.exam_date}
      />

      <Card title="Next two weeks">
        <PlanCalendar plan={plan} />
      </Card>

      <Card title="Band trajectory">
        <div className="pl-charts">
          {SKILLS.map((skill) => (
            <BandChart
              key={skill}
              skill={skill}
              title={SKILL_NAMES[skill]}
              points={progress.trajectory[skill]}
              target={progress.targets?.[skill] ?? null}
            />
          ))}
        </div>
        {rows.length ? (
          <details>
            <summary>Show as a table</summary>
            <table className="pl-table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Skill</th>
                  <th>Attempt band</th>
                  <th>Estimated band</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r, i) => (
                  <tr key={i}>
                    <td>{shortDate(r.date)}</td>
                    <td>{SKILL_NAMES[r.skill]}</td>
                    <td>{r.band.toFixed(1)}</td>
                    <td>{r.estimate.toFixed(1)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </details>
        ) : null}
      </Card>

      {(["writing", "speaking"] as const).map((skill) =>
        Object.keys(progress.criteria[skill]).length ? (
          <Card key={skill} title={`${SKILL_NAMES[skill]} criteria`}>
            <CriteriaBreakdown criteria={progress.criteria[skill]} />
          </Card>
        ) : null,
      )}

      <p className="pl-muted">{progress.note}</p>
    </div>
  );
}
