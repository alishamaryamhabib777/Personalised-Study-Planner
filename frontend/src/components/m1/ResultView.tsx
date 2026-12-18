import { BandScore, Button, Card, formatTime } from "@/components/ui";
import type { SessionResult } from "@/lib/m1Api";
import { TYPE_LABELS } from "./labels";

const HINTS: Record<string, string> = {
  misread_not_given: "Check whether the text really settles the statement, or just mentions the topic.",
  word_limit_exceeded: "Over the word limit: no more than two words and/or a number.",
  spelling: "Close. Check the spelling.",
  unanswered: "No answer given. A guess costs nothing in IELTS.",
};

export interface ResultViewProps {
  result: SessionResult;
  /** Id of the question whose evidence is shown. */
  selected: string | null;
  onSelect: (id: string) => void;
  onAgain: () => void;
}

export function ResultView({ result, selected, onSelect, onAgain }: ResultViewProps) {
  return (
    <>
      <Card title="Your result">
        <BandScore band={result.band} label={result.band_is_estimate ? "Estimated band" : "Band"} />
        <p>
          {result.correct} of {result.total} correct. {result.note}
        </p>
        <table className="m1-table">
          <thead>
            <tr>
              <th>Question type</th>
              <th>Correct</th>
              <th>Average time</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(result.by_type).map(([type, row]) => (
              <tr key={type}>
                <td>{TYPE_LABELS[type] ?? type}</td>
                <td>
                  {row.correct} / {row.total}
                </td>
                <td>{Math.round(row.avg_time_sec)} s</td>
              </tr>
            ))}
          </tbody>
        </table>
        <Button onClick={onAgain}>Practise again</Button>
      </Card>
      <Card title="Your answers">
        {result.questions.map((q, i) => (
          <div key={q.id} className={`m1-answer m1-answer--${q.correct ? "right" : "wrong"}`}>
            <p>
              <strong>{i + 1}.</strong> {q.row ? `${q.row}, ${q.column}: ` : ""}
              {q.question}
            </p>
            <p>
              {q.correct ? "Correct" : "Wrong"}. Your answer: {q.your_answer || "none"}
              {q.correct ? "" : `. Correct answer: ${q.correct_answer}`}
              {q.start_sec !== undefined ? `. Heard at ${formatTime(q.start_sec)}` : ""}
            </p>
            {q.error_tag && HINTS[q.error_tag] ? <p className="ui-field__hint">{HINTS[q.error_tag]}</p> : null}
            <Button size="sm" variant="secondary" aria-pressed={selected === q.id} onClick={() => onSelect(q.id)}>
              Show in text
            </Button>
          </div>
        ))}
      </Card>
    </>
  );
}
