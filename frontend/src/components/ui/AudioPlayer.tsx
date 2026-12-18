"use client";

import { useRef, useState } from "react";

export interface AudioPlayerProps {
  src: string;
  /** Listening mode: one play only, no seeking, as in the real exam. */
  playOnce?: boolean;
  onEnded?: () => void;
}

export function AudioPlayer({ src, playOnce = false, onEnded }: AudioPlayerProps) {
  const [finished, setFinished] = useState(false);
  const ref = useRef<HTMLAudioElement>(null);

  if (!playOnce) {
    return <audio controls src={src} onEnded={onEnded} style={{ width: "100%" }} />;
  }
  return (
    <div>
      <audio
        ref={ref}
        src={src}
        onEnded={() => {
          setFinished(true);
          onEnded?.();
        }}
      />
      <button
        type="button"
        className="ui-btn ui-btn--primary"
        disabled={finished}
        onClick={() => ref.current?.play()}
      >
        {finished ? "Played" : "Play (once only)"}
      </button>
    </div>
  );
}
