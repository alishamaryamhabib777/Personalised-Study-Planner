"use client";

import { useState } from "react";
import { Button, Card, Timer } from "@/components/ui";
import type { ReadingContent } from "@/lib/m1Api";
import { Highlighted } from "./Highlighted";
import { TYPE_LABELS } from "./labels";
import "./m1.css";
import { QuestionList } from "./QuestionList";
import { ResultView } from "./ResultView";
import { StartForm } from "./StartForm";
import { useSession } from "./useSession";

const TYPES = ["mcq", "tfng", "matching_headings", "sentence_completion", "short_answer"];

export function ReadingPractice() {
  const { content, answers, result, busy, error, ...session } = useSession<ReadingContent>("reading");
  const [selected, setSelected] = useState<string | null>(null);

  const alert = error ? (
    <p role="alert" className="ui-field__error">
      {error}
    </p>
  ) : null;

  if (!content) {
    return (
      <>
        <h1>Reading practice</h1>
        {alert}
        <StartForm
          title="Start a reading set"
          types={TYPES.map((t): [string, string] => [t, TYPE_LABELS[t]])}
          busy={busy}
          onStart={session.start}
        />
      </>
    );
  }

  const evidence = result?.questions.find((q) => q.id === selected)?.evidence_sentence ?? null;
  return (
    <>
      <div className="m1-head">
        <h1>{content.title}</h1>
        {!result ? (
          <Button variant="ghost" size="sm" onClick={session.reset}>
            Choose a different set
          </Button>
        ) : null}
      </div>
      {content.notice ? <p>{content.notice}</p> : null}
      <div className="m1-columns">
        <div className="m1-passage">
          <Card>
            {content.paragraphs.map((p) => (
              <p key={p.label}>
                <strong>{p.label}</strong> <Highlighted text={p.text} sentence={evidence} />
              </p>
            ))}
          </Card>
        </div>
        <div>
          {result ? (
            <ResultView
              result={result}
              selected={selected}
              onSelect={setSelected}
              onAgain={() => {
                setSelected(null);
                session.reset();
              }}
            />
          ) : (
            <>
              {content.time_limit_sec ? (
                <Timer seconds={content.time_limit_sec} label="Time left" autoStart onComplete={session.submit} />
              ) : null}
              <QuestionList
                questions={content.questions}
                instructions={content.instructions}
                answers={answers}
                onAnswer={session.answer}
                onFocus={session.focus}
              />
              {alert}
              <Button size="lg" loading={busy} onClick={session.submit}>
                Submit answers
              </Button>
            </>
          )}
        </div>
      </div>
    </>
  );
}
