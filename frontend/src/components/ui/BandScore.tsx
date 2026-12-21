export interface BandScoreProps {
  /** 0-9 in 0.5 steps. */
  band: number;
  label?: string;
}

function tier(band: number): "good" | "ok" | "low" {
  if (band >= 7) return "good";
  if (band >= 5.5) return "ok";
  return "low";
}

export function BandScore({ band, label }: BandScoreProps) {
  return (
    <div className={`ui-band ui-band--${tier(band)}`}>
      <span className="ui-band__value">{band.toFixed(1)}</span>
      <span className="ui-band__rule" aria-hidden="true" />
      {label ? <span className="ui-band__label">{label}</span> : null}
    </div>
  );
}
