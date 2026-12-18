/** Scroll to the sentence when it is first marked. Defined here so it runs once per mark. */
function showMark(mark: HTMLElement | null) {
  mark?.scrollIntoView({ block: "nearest" });
}

/** Text with one sentence marked. Spacing, case and quote style may differ. */
export function Highlighted({ text, sentence }: { text: string; sentence: string | null }) {
  if (!sentence) return <>{text}</>;
  const pattern = sentence
    .trim()
    .split(/\s+/)
    .map((word) =>
      word
        .replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
        .replace(/['’]/g, "['’]")
        .replace(/["“”]/g, '["“”]'),
    )
    .join("\\s+");
  const found = new RegExp(pattern, "i").exec(text);
  if (!found) return <>{text}</>;
  const end = found.index + found[0].length;
  return (
    <>
      {text.slice(0, found.index)}
      <mark key={sentence} ref={showMark}>
        {found[0]}
      </mark>
      {text.slice(end)}
    </>
  );
}
