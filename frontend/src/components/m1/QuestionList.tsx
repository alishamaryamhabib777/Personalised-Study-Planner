import { Fragment } from "react";
import { Card } from "@/components/ui";
import type { Question } from "@/lib/m1Api";
import { TYPE_LABELS } from "./labels";

const GAP = "______";
const TFNG = ["TRUE", "FALSE", "NOT GIVEN"].map((key) => ({ key, text: "" }));

interface AnswerProps {
  question: Question;
  value: string;
  onChange: (value: string) => void;
}

function AnswerInput({ question: q, value, onChange }: AnswerProps) {
  if (q.type === "matching_headings") {
    return (
      <label>
        {q.question}{" "}
        <select className="ui-field__input" value={value} onChange={(e) => onChange(e.target.value)}>
          <option value="">Choose a heading</option>
          {q.options?.map((o) => (
            <option key={o.key} value={o.key}>
              {o.key}. {o.text}
            </option>
          ))}
        </select>
      </label>
    );
  }
  if (q.type === "tfng" || q.options) {
    return (
      <fieldset className="m1-choices">
        <legend>{q.question}</legend>
        {(q.options ?? TFNG).map((o) => (
          <label key={o.key}>
            <input type="radio" name={q.id} checked={value === o.key} onChange={() => onChange(o.key)} />{" "}
            {o.text ? `${o.key}. ${o.text}` : o.key}
          </label>
        ))}
      </fieldset>
    );
  }

  const input = (
    <input
      className="ui-field__input m1-gap"
      aria-label={`Answer to: ${q.question.replace(GAP, "gap")}`}
      value={value}
      maxLength={200}
      autoComplete="off"
      spellCheck={false}
      onChange={(e) => onChange(e.target.value)}
    />
  );
  const [before, after] = q.question.split(GAP);
  return (
    <div>
      {q.row ? <strong>{`${q.row}, ${q.column}: `}</strong> : null}
      {before} {after === undefined ? <br /> : null}
      {input} {after}
    </div>
  );
}

export interface QuestionListProps {
  questions: Question[];
  instructions: Record<string, string>;
  answers: Record<string, string>;
  onAnswer: (id: string, value: string) => void;
  onFocus: (id: string) => void;
}

/** The questions, with the instructions shown each time the question type changes. */
export function QuestionList({ questions, instructions, answers, onAnswer, onFocus }: QuestionListProps) {
  return (
    <Card title="Questions">
      {questions.map((q, i) => (
        <Fragment key={q.id}>
          {questions[i - 1]?.type !== q.type ? (
            <div className="m1-instructions">
              <strong>{TYPE_LABELS[q.type] ?? q.type}</strong>
              <p>{instructions[q.type]}</p>
            </div>
          ) : null}
          <div className="m1-question" onFocus={() => onFocus(q.id)}>
            <span className="m1-number">{i + 1}</span>
            <AnswerInput question={q} value={answers[q.id] ?? ""} onChange={(value) => onAnswer(q.id, value)} />
          </div>
        </Fragment>
      ))}
    </Card>
  );
}
