"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui";
import type { Accent, ListeningContent } from "@/lib/m1Api";

const LANGUAGE: Record<Accent, string> = {
  british: "en-GB",
  australian: "en-AU",
  north_american: "en-US",
};

/** Development stand-in while the server has no text-to-speech: the browser reads the script once. */
export function BrowserVoicePlayer({ script }: { script: NonNullable<ListeningContent["browser_script"]> }) {
  const [state, setState] = useState<"ready" | "playing" | "played">("ready");

  useEffect(() => () => window.speechSynthesis?.cancel(), []);

  function play() {
    setState("playing");
    const voices = window.speechSynthesis.getVoices();
    const speakers = [...new Set(script.map((t) => t.speaker))];
    script.forEach((turn, i) => {
      const speech = new SpeechSynthesisUtterance(turn.text);
      speech.lang = LANGUAGE[turn.accent];
      speech.voice = voices.find((v) => v.lang === speech.lang) ?? null;
      speech.pitch = speakers.indexOf(turn.speaker) % 2 ? 0.8 : 1.1;
      if (i === script.length - 1) speech.onend = () => setState("played");
      window.speechSynthesis.speak(speech);
    });
  }

  return (
    <>
      <Button disabled={state !== "ready"} onClick={play}>
        {{ ready: "Play (once only)", playing: "Playing", played: "Played" }[state]}
      </Button>
      <p className="ui-field__hint">Test voice from your browser. Recorded voices need a text-to-speech key.</p>
    </>
  );
}
