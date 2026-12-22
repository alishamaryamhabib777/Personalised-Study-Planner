"use client";

import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { BandScore, Button, Card, CriteriaBreakdown, TextArea } from "@/components/ui";
import { useJob, usePersisted } from "@/lib/practiceStore";
import {
  generateWriting,
  openWriting,
  submitWriting,
  type WritingContent,
  type WritingResult,
} from "@/lib/writingApi";

function ChartFallback({ content }: { content: WritingContent }) {
  if (!content.chart) return null;
  if (content.chart_image) {
    // eslint-disable-next-line @next/next/no-img-element
    return <img src={content.chart_image} alt={content.chart.title} className="ui-figure" />;
  }
  return (
    <Card title={content.chart.title}>
      {content.chart.series.map((series) => (
        <p key={series.name}><strong>{series.name}: </strong>{content.chart?.labels.map((label, i) => `${label} ${series.values[i]}%`).join(", ")}</p>
      ))}
    </Card>
  );
}

export function WritingPractice() {
  const params = useSearchParams();
  const contentId = params.get("content");
  const taskId = params.get("task");
  // Saved in this tab, so moving to another page and back keeps the prompt, essay and result.
  const base = `fenzo.writing.${contentId ?? "own"}`;
  const [content, setContent, restored] = usePersisted<WritingContent | null>(`${base}.content`, null);
  const [task, setTask] = useState<1 | 2>(2);
  const [moduleType, setModuleType] = useState<"academic" | "general_training">("academic");
  const [chart, setChart] = useState<"line" | "bar" | "pie">("line");
  const [essayType, setEssayType] = useState("opinion");
  const [essay, setEssay] = usePersisted(`${base}.essay`, "");
  const [previousEssay, setPreviousEssay] = usePersisted(`${base}.previous`, "");
  const [previousCriteria, setPreviousCriteria] = usePersisted<Record<string, number> | null>(`${base}.previousCriteria`, null);
  const [result, setResult] = usePersisted<WritingResult | null>(`${base}.result`, null);
  const [error, setError] = useState("");

  // Generating and scoring keep running if the student opens another page.
  const loader = useJob<WritingContent>(`${base}.load`, setContent, setError);
  const scorer = useJob<WritingResult>(
    `${base}.submit`,
    (next) => {
      setPreviousEssay(essay);
      setPreviousCriteria(next.criteria);
      setResult(next);
    },
    setError,
  );
  const busy = loader.busy || scorer.busy;
  const { run: runLoad } = loader;

  useEffect(() => {
    if (restored && contentId && content?.content_id !== contentId) runLoad(() => openWriting(contentId));
  }, [restored, contentId, content, runLoad]);

  function start() {
    setError("");
    loader.run(() =>
      generateWriting({
        task,
        // Task 1 here is the Academic chart task; General Training letters are not offered.
        module_type: task === 1 ? "academic" : moduleType,
        ...(task === 1 ? { chart } : { essay_type: essayType }),
        planned_task_id: taskId,
      }),
    );
  }

  function submit() {
    if (!content) return;
    setError("");
    scorer.run(() =>
      submitWriting({
        content_id: content.content_id,
        session_id: content.session_id,
        module_type: content.module_type,
        planned_task_id: taskId ?? content.planned_task_id,
        essay,
        previous_essay: previousEssay || null,
        previous_criteria: previousCriteria,
      }),
    );
  }

  if (result) {
    return (
      <div className="ui-stack">
        <Card title="Your Writing band (estimate)">
          <BandScore band={result.band} label="Overall" />
          <CriteriaBreakdown criteria={result.criteria} />
        </Card>
        {result.under_word_limit ? (
          <Card title="Word limit warning">
            <p>You wrote {result.word_count} words. The minimum is {result.minimum_words} words.</p>
          </Card>
        ) : null}
        <Card title="Sentence-level feedback">
          {result.sentence_feedback.length ? (
            <ul>{result.sentence_feedback.map((item) => <li key={`${item.sentence}-${item.category}`}><strong>Sentence {item.sentence} ({item.category}):</strong> {item.comment}</li>)}</ul>
          ) : <p>No specific sentence issues were detected.</p>}
          {result.repeated_words.length ? <p><strong>Repeated words:</strong> {result.repeated_words.join(", ")}</p> : null}
        </Card>
        {result.revision_diff ? (
          <Card title="Revision tracker">
            <p>Added words: {result.revision_diff.added_words}; removed words: {result.revision_diff.removed_words}</p>
            {Object.entries(result.revision_diff.criterion_changes).map(([key, change]) => (
              <p key={key}>{key.toUpperCase()}: {change > 0 ? "+" : ""}{change}</p>
            ))}
          </Card>
        ) : null}
        {result.model_answer ? <Card title="Band 8 model response"><p>{result.model_answer}</p></Card> : null}
        <small className="ui-note">Sent to your study planner: {result.planner.status ?? "unknown"}</small>
        <div className="ui-row">
          <Button variant="secondary" onClick={() => setResult(null)}>
            Revise this essay
          </Button>
          <Button
            onClick={() => {
              setResult(null);
              setContent(null);
              setEssay("");
              setPreviousEssay("");
              setPreviousCriteria(null);
            }}
          >
            New prompt
          </Button>
        </div>
      </div>
    );
  }

  if (!content) {
    return (
      <Card title="Choose a task" className="ui-card--narrow">
        <p>Generate an Academic Task 1 chart or a Task 2 essay question.</p>
        <div className="ui-row">
          <label className="ui-field">
            <span className="ui-field__label">Task</span>
            <select className="ui-field__input" value={task} onChange={(e) => setTask(Number(e.target.value) as 1 | 2)}>
              <option value={1}>Task 1 (Academic chart)</option>
              <option value={2}>Task 2 (essay)</option>
            </select>
          </label>
          {task === 1 ? (
            <label className="ui-field">
              <span className="ui-field__label">Chart</span>
              <select className="ui-field__input" value={chart} onChange={(e) => setChart(e.target.value as "line" | "bar" | "pie")}>
                <option value="line">Line graph</option>
                <option value="bar">Bar chart</option>
                <option value="pie">Pie chart</option>
              </select>
            </label>
          ) : (
            <>
              <label className="ui-field">
                <span className="ui-field__label">Essay type</span>
                <select className="ui-field__input" value={essayType} onChange={(e) => setEssayType(e.target.value)}>
                  <option value="opinion">Opinion</option>
                  <option value="discussion">Discuss both views</option>
                  <option value="problem_solution">Problem and solution</option>
                  <option value="advantages_disadvantages">Advantages and disadvantages</option>
                  <option value="two_part">Two-part question</option>
                </select>
              </label>
              <label className="ui-field">
                <span className="ui-field__label">Module</span>
                <select className="ui-field__input" value={moduleType} onChange={(e) => setModuleType(e.target.value as "academic" | "general_training")}>
                  <option value="academic">Academic</option>
                  <option value="general_training">General Training</option>
                </select>
              </label>
            </>
          )}
        </div>
        <Button onClick={start} loading={busy}>Generate prompt</Button>
        {error ? <p role="alert" className="ui-alert">{error}</p> : null}
      </Card>
    );
  }

  return (
    <div className="ui-stack">
      <div className="ui-row" style={{ justifyContent: "flex-end" }}>
        <Button
          variant="ghost"
          size="sm"
          onClick={() => {
            if (essay.trim() && !window.confirm("Quit this task? Your essay will be thrown away.")) return;
            setContent(null);
            setEssay("");
            setPreviousEssay("");
            setPreviousCriteria(null);
          }}
        >
          Quit this task
        </Button>
      </div>
      <Card title={`Task ${content.task}`}>
        <p>{content.prompt}</p>
        <ChartFallback content={content} />
      </Card>
      <TextArea
        label={`Your Task ${content.task} essay`}
        hint={`Minimum ${content.task === 1 ? 150 : 250} words`}
        value={essay}
        onChange={(e) => setEssay(e.target.value)}
        rows={16}
      />
      <Button size="lg" className="ui-self-start" onClick={submit} disabled={essay.trim().length === 0} loading={busy}>Submit for band estimate</Button>
      {error ? <p role="alert" className="ui-alert">{error}</p> : null}
    </div>
  );
}
