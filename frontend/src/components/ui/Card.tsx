import type { ReactNode } from "react";

export interface CardProps {
  title?: string;
  footer?: ReactNode;
  children: ReactNode;
  className?: string;
}

export function Card({ title, footer, children, className }: CardProps) {
  return (
    <section className={["ui-card", className ?? ""].filter(Boolean).join(" ")}>
      {title ? <h3 className="ui-card__title">{title}</h3> : null}
      {children}
      {footer ? <div className="ui-card__footer">{footer}</div> : null}
    </section>
  );
}
