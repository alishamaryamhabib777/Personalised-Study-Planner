import type { Mark } from "@/lib/speakingApi";

const STYLES = {
  filler: { background: "rgba(255, 193, 7, 0.35)", borderRadius: 4, padding: "0 2px" },
  self_correction: { textDecoration: "underline wavy", textDecorationColor: "#d98a00" },
  low_confidence: { textDecoration: "underline dotted" },
} as const;

export function HighlightedTranscript({ marks }: { marks: Mark[] }) {
  return (
    <div>
      <p style={{ lineHeight: 1.9 }}>
        {marks.map((m, i) => (
          <span key={i}>
            {m.pause_before ? <span title="Pause over 1 second"> [pause] </span> : " "}
            <span
              style={{
                ...(m.filler ? STYLES.filler : {}),
                ...(m.self_correction ? STYLES.self_correction : {}),
                ...(m.low_confidence ? STYLES.low_confidence : {}),
              }}
            >
              {m.word}
            </span>
          </span>
        ))}
      </p>
      <small style={{ opacity: 0.75 }}>
        Highlighted: filler words, wavy underline = self-correction, dotted = low recognition
        confidence, [pause] = gap over 1 second.
      </small>
    </div>
  );
}
