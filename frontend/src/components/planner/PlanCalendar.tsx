import { SKILL_NAMES, shortDate, type Plan } from "@/lib/plannerApi";

/** The coming days, one row per day. */
export function PlanCalendar({ plan }: { plan: Plan }) {
  return (
    <ol className="pl-days">
      {plan.days.map((day) => {
        const minutes = day.tasks.reduce((sum, t) => sum + t.minutes, 0);
        const isToday = day.date === plan.today;
        return (
          <li key={day.date} className={`pl-day${isToday ? " pl-day--today" : ""}`}>
            <div>
              <div className="pl-day__date">
                {isToday ? "Today" : shortDate(day.date)}
              </div>
              {day.tasks.length ? <div className="pl-muted">{minutes} min</div> : null}
            </div>
            <div className="pl-day__items">
              {day.day_off ? <span className="pl-muted">Day off</span> : null}
              {!day.day_off && day.tasks.length === 0 ? <span className="pl-muted">Free</span> : null}
              {day.tasks.map((t) => (
                <span
                  key={t.id}
                  className={`pl-chip pl-chip--${t.status}`}
                  data-skill={t.skill}
                  title={t.reason}
                >
                  <span className="pl-chip__dot" aria-hidden="true" />
                  {t.task_type === "diagnostic" ? `${SKILL_NAMES[t.skill]} test` : t.title}
                  {t.status === "done" ? " (done)" : t.status === "missed" ? " (missed)" : ""}
                </span>
              ))}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
