"use client";

import type { FormEvent } from "react";
import { Button, Card, TextField } from "@/components/ui";
import type { Settings } from "@/lib/m1Api";

export interface StartFormProps {
  title: string;
  /** Question types to choose from, as [id, name]. Reading only. */
  types?: [string, string][];
  /** Listening only. */
  sections?: [number, string][];
  busy: boolean;
  onStart: (settings: Settings) => void;
}

export function StartForm({
  title,
  types = [],
  sections,
  busy,
  onStart,
}: StartFormProps) {
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const type = String(form.get("type") ?? "");
    const section = Number(form.get("section") ?? 0);
    onStart({
      topic: String(form.get("topic") ?? "").trim() || undefined,
      question_types: type ? [type] : undefined,
      difficulty: Number(form.get("difficulty")),
      timed: form.get("timed") === "on",
      section: section || undefined,
      audio_seconds: Number(form.get("audio_seconds") ?? 0) || undefined,
      module_type: sections
        ? undefined
        : form.get("module") === "general_training"
          ? "general_training"
          : "academic",
    });
  }

  return (
    <Card title={title} className="ui-card--narrow">
      <form onSubmit={submit}>
        <TextField
          label="Topic"
          name="topic"
          placeholder="science"
          maxLength={80}
          hint="Leave empty for science"
        />
        {sections ? (
          <label className="ui-field">
            <span className="ui-field__label">Section</span>
            <select
              name="section"
              className="ui-field__input"
              defaultValue={sections[0][0]}
            >
              {sections.map(([id, name]) => (
                <option key={id} value={id}>
                  {name}
                </option>
              ))}
            </select>
          </label>
        ) : (
          <>
            <label className="ui-field">
              <span className="ui-field__label">Module</span>
              <select
                name="module"
                className="ui-field__input"
                defaultValue="academic"
              >
                <option value="academic">Academic</option>
                <option value="general_training">General Training</option>
              </select>
            </label>
            <label className="ui-field">
              <span className="ui-field__label">Question type</span>
              <select name="type" className="ui-field__input" defaultValue="">
                <option value="">All types</option>
                {types.map(([id, name]) => (
                  <option key={id} value={id}>
                    {name}
                  </option>
                ))}
              </select>
            </label>
          </>
        )}
        <label className="ui-field">
          <span className="ui-field__label">Difficulty</span>
          <select
            name="difficulty"
            className="ui-field__input"
            defaultValue="0.5"
          >
            <option value="0.3">Easy</option>
            <option value="0.5">Medium</option>
            <option value="0.8">Hard</option>
          </select>
        </label>
        {sections ? (
          <TextField
            label="Audio length (seconds)"
            name="audio_seconds"
            type="number"
            min={30}
            max={360}
            defaultValue={180}
            required
            hint="30 to 360. Recordings under 150 seconds have fewer questions"
          />
        ) : (
          <p>
            <label className="ui-check">
              <input type="checkbox" name="timed" /> Exam timing (90 seconds per
              question)
            </label>
          </p>
        )}
        <Button type="submit" loading={busy}>
          Start
        </Button>
        {busy ? (
          <p role="status">Preparing your questions. This can take a minute.</p>
        ) : null}
      </form>
    </Card>
  );
}
