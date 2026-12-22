"use client";

import { useEffect, useState } from "react";
import { AudioPlayer, Button, Card, Timer } from "@/components/ui";
import { loadRecording, type ListeningContent } from "@/lib/m1Api";
import { BrowserVoicePlayer } from "./BrowserVoicePlayer";
import { Highlighted } from "./Highlighted";
import "./m1.css";
import { QuestionList } from "./QuestionList";
import { ResultView } from "./ResultView";
import { StartForm } from "./StartForm";
import { useSession } from "./useSession";

const SECTIONS: [number, string][] = [
  [1, "Section 1: everyday conversation"],
  [2, "Section 2: everyday monologue"],
  [3, "Section 3: academic discussion"],
  [4, "Section 4: academic lecture"],
];

export function ListeningPractice() {
  const { content, answers, result, busy, error, ...session } = useSession<ListeningContent>("listening");
  const [recording, setRecording] = useState<string | null>(null);
  const [audioError, setAudioError] = useState<string | null>(null);
  // Time to read the questions comes first, then the recording, once.
  const [ready, setReady] = useState(false);
  const [selected, setSelected] = useState<string | null>(null);

  useEffect(() => {
    setReady(false);
    setSelected(null);
    setRecording(null);
    setAudioError(null);
    if (!content?.has_audio) return;
    let current = true;
    let url: string | null = null;
    loadRecording(content.content_id)
      .then((loaded) => {
        if (!current) return URL.revokeObjectURL(loaded);
        url = loaded;
        setRecording(loaded);
      })
      .catch((e: unknown) => {
        if (current) setAudioError(e instanceof Error ? e.message : "The recording could not be loaded");
      });
    return () => {
      current = false;
      if (url) URL.revokeObjectURL(url);
    };
  }, [content]);

  const message = error ?? audioError;
  const alert = message ? (
    <p role="alert" className="ui-field__error">
      {message}
    </p>
  ) : null;

  if (!content) {
    return (
      <>
        <h1>Listening practice</h1>
        {alert}
        <StartForm title="Start a listening set" sections={SECTIONS} busy={busy} onStart={session.start} />
      </>
    );
  }

  if (result) {
    const evidence = result.questions.find((q) => q.id === selected)?.evidence_sentence ?? null;
    return (
      <>
        <h1>{content.title}</h1>
        <div className="m1-columns">
          <div className="m1-passage">
            <Card title="Transcript">
              {recording ? <AudioPlayer key="review" src={recording} /> : null}
              {result.transcript?.map((turn, i) => (
                <p key={i}>
                  <strong>{turn.speaker}:</strong> <Highlighted text={turn.text} sentence={evidence} />
                </p>
              ))}
            </Card>
          </div>
          <div>
            <ResultView result={result} selected={selected} onSelect={setSelected} onAgain={session.reset} />
          </div>
        </div>
      </>
    );
  }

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
      <p>{content.section_label}</p>
      {content.notice ? <p>{content.notice}</p> : null}
      <Card title={ready ? "Recording" : "Read the questions first"}>
        {!ready ? (
          <>
            <Timer
              key={content.content_id}
              seconds={content.question_time_sec}
              label="The recording opens in"
              autoStart
              onComplete={() => setReady(true)}
            />
            <Button variant="secondary" onClick={() => setReady(true)}>
              I am ready
            </Button>
          </>
        ) : content.browser_script ? (
          <BrowserVoicePlayer script={content.browser_script} />
        ) : recording ? (
          <AudioPlayer key={content.content_id} src={recording} playOnce />
        ) : audioError ? null : (
          <p role="status">Loading the recording.</p>
        )}
      </Card>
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
  );
}
