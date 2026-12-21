import type { Mark } from "@/lib/speakingApi";


export function HighlightedTranscript({ marks }: { marks: Mark[] }) {
  return (
    <div>
      <p className="sp-transcript">
        {marks.map((m, i) => (
          <span key={i}>
            {m.pause_before ? <span className="sp-pause" title="Pause over 1 second"> [pause] </span> : " "}
            <span
              className={[
                m.filler ? "sp-filler" : "",
                m.self_correction ? "sp-correction" : "",
                m.low_confidence ? "sp-unsure" : "",
              ]
                .filter(Boolean)
                .join(" ") || undefined}
            >
              {m.word}
            </span>
          </span>
        ))}
      </p>
      <small className="ui-note">
        Highlighted: filler words, wavy underline = self-correction, dotted = low recognition
        confidence, [pause] = gap over 1 second.
      </small>
    </div>
  );
}
