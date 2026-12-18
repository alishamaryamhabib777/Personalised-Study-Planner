import { useId } from "react";
import type { InputHTMLAttributes, TextareaHTMLAttributes } from "react";

interface BaseProps {
  label: string;
  error?: string;
  hint?: string;
}

export type TextFieldProps = BaseProps & InputHTMLAttributes<HTMLInputElement>;
export type TextAreaProps = BaseProps & TextareaHTMLAttributes<HTMLTextAreaElement>;

export function TextField({ label, error, hint, id, ...rest }: TextFieldProps) {
  const autoId = useId();
  const fieldId = id ?? autoId;
  return (
    <div className="ui-field">
      <label className="ui-field__label" htmlFor={fieldId}>
        {label}
      </label>
      <input id={fieldId} className="ui-field__input" aria-invalid={Boolean(error)} {...rest} />
      {hint && !error ? <span className="ui-field__hint">{hint}</span> : null}
      {error ? <span className="ui-field__error" role="alert">{error}</span> : null}
    </div>
  );
}

/** Use for the Part 2 notes box, essay input, etc. */
export function TextArea({ label, error, hint, id, rows = 5, ...rest }: TextAreaProps) {
  const autoId = useId();
  const fieldId = id ?? autoId;
  return (
    <div className="ui-field">
      <label className="ui-field__label" htmlFor={fieldId}>
        {label}
      </label>
      <textarea id={fieldId} rows={rows} className="ui-field__input" aria-invalid={Boolean(error)} {...rest} />
      {hint && !error ? <span className="ui-field__hint">{hint}</span> : null}
      {error ? <span className="ui-field__error" role="alert">{error}</span> : null}
    </div>
  );
}
