"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { Button, Card, TextField } from "@/components/ui";
import { SKILLS, SKILL_NAMES, WEEKDAYS, getGoal, saveGoal, type Goal } from "@/lib/plannerApi";
import "./planner.css";

const BANDS = Array.from({ length: 11 }, (_, i) => 4 + i * 0.5); // 4.0 ... 9.0
const MIN_DAYS_AHEAD = 7;

function localIsoDate(offsetDays: number): string {
  const day = new Date();
  day.setDate(day.getDate() + offsetDays);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${day.getFullYear()}-${pad(day.getMonth() + 1)}-${pad(day.getDate())}`;
}

const EMPTY: Goal = {
  module_type: "academic",
  target_overall: 6.5,
  skill_targets: {},
  exam_date: "",
  minutes_per_day: 60,
  days_off: [],
};

/** Onboarding: the student's goal. Also used to change it later. */
export function OnboardingForm() {
  const router = useRouter();
  const [goal, setGoal] = useState<Goal>(EMPTY);
  const [isChange, setIsChange] = useState(false);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getGoal()
      .then((saved) => {
        if (saved) {
          setGoal(saved);
          setIsChange(true);
        }
      })
      .catch(() => undefined) // a new student simply starts with the empty form
      .finally(() => setLoading(false));
  }, []);

  const set = <K extends keyof Goal>(key: K, value: Goal[K]) => setGoal((g) => ({ ...g, [key]: value }));

  function setSkillTarget(skill: (typeof SKILLS)[number], value: string) {
    const targets = { ...goal.skill_targets };
    if (value) targets[skill] = Number(value);
    else delete targets[skill];
    set("skill_targets", targets);
  }

  function toggleDayOff(day: number) {
    const off = goal.days_off.includes(day)
      ? goal.days_off.filter((d) => d !== day)
      : [...goal.days_off, day].sort();
    set("days_off", off);
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (goal.days_off.length === 7) {
      setError("Keep at least one study day a week.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await saveGoal(goal);
      router.push("/dashboard");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Something went wrong");
      setBusy(false);
    }
  }

  if (loading) return <p className="pl-muted">Loading…</p>;

  return (
    <div className="pl-page">
      <h1>{isChange ? "Change your goal" : "Set your IELTS goal"}</h1>
      <p className="pl-muted">
        {isChange
          ? "Your plan will be rebuilt from tomorrow. Today's tasks stay as they are."
          : "Tell us your target and your time. Your plan starts with a short test of about 40 minutes."}
      </p>
      <Card className="ui-card--narrow">
        <form className="pl-form" onSubmit={submit}>
          <fieldset>
            <legend>Which test are you taking?</legend>
            <div className="pl-options">
              {(
                [
                  ["academic", "Academic"],
                  ["general_training", "General Training"],
                ] as const
              ).map(([value, label]) => (
                <label key={value}>
                  <input
                    type="radio"
                    name="module_type"
                    checked={goal.module_type === value}
                    onChange={() => set("module_type", value)}
                  />
                  {label}
                </label>
              ))}
            </div>
          </fieldset>

          <div className="ui-field">
            <label className="ui-field__label" htmlFor="target_overall">
              Target overall band
            </label>
            <select
              id="target_overall"
              className="ui-field__input"
              value={goal.target_overall}
              onChange={(e) => set("target_overall", Number(e.target.value))}
            >
              {BANDS.map((b) => (
                <option key={b} value={b}>
                  {b.toFixed(1)}
                </option>
              ))}
            </select>
          </div>

          <details open={Object.keys(goal.skill_targets).length > 0}>
            <summary>Set a different target for a skill (optional)</summary>
            <div className="pl-targets">
              {SKILLS.map((skill) => (
                <div className="ui-field" key={skill}>
                  <label className="ui-field__label" htmlFor={`target_${skill}`}>
                    {SKILL_NAMES[skill]}
                  </label>
                  <select
                    id={`target_${skill}`}
                    className="ui-field__input"
                    value={goal.skill_targets[skill] ?? ""}
                    onChange={(e) => setSkillTarget(skill, e.target.value)}
                  >
                    <option value="">Same as overall</option>
                    {BANDS.map((b) => (
                      <option key={b} value={b}>
                        {b.toFixed(1)}
                      </option>
                    ))}
                  </select>
                </div>
              ))}
            </div>
          </details>

          <TextField
            label="Exam date"
            type="date"
            required
            min={localIsoDate(MIN_DAYS_AHEAD)}
            value={goal.exam_date}
            onChange={(e) => set("exam_date", e.target.value)}
            hint={`At least ${MIN_DAYS_AHEAD} days from today.`}
          />

          <TextField
            label="Minutes you can study each day"
            type="number"
            required
            min={15}
            max={240}
            step={5}
            value={goal.minutes_per_day}
            onChange={(e) => set("minutes_per_day", Number(e.target.value))}
            hint="Between 15 and 240 minutes."
          />

          <fieldset>
            <legend>Days off (no study)</legend>
            <div className="pl-options">
              {WEEKDAYS.map((name, day) => (
                <label key={name}>
                  <input
                    type="checkbox"
                    checked={goal.days_off.includes(day)}
                    onChange={() => toggleDayOff(day)}
                  />
                  {name}
                </label>
              ))}
            </div>
          </fieldset>

          {error ? (
            <p role="alert" className="pl-error">
              {error}
            </p>
          ) : null}
          <Button type="submit" size="lg" loading={busy}>
            {isChange ? "Update my plan" : "Create my plan"}
          </Button>
        </form>
      </Card>
    </div>
  );
}
