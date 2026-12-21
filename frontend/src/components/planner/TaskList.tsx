import { Button } from "@/components/ui";
import { SKILL_NAMES, shortDate, startLink, type PlanTask } from "@/lib/plannerApi";

const TYPE_LABELS: Record<PlanTask["task_type"], string> = {
  diagnostic: "Starting test",
  practice: "Practice",
  drill: "Focused drill",
  review: "Review",
};

/** Today's tasks, each with its "why this task" note and a Start button. */
export function TaskList({ tasks }: { tasks: PlanTask[] }) {
  if (tasks.length === 0) {
    return <p className="pl-muted">Nothing planned today. Enjoy the rest.</p>;
  }
  return (
    <ul className="pl-tasks">
      {tasks.map((task) => {
        const link = startLink(task);
        return (
          <li key={task.id} className={`pl-task pl-task--${task.status}`} data-skill={task.skill}>
            <span className="pl-task__mark" aria-hidden="true">
              {task.status === "done" ? (
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={3} strokeLinecap="round" strokeLinejoin="round">
                  <path d="M5 12.5l4.5 4.5L19 7.5" />
                </svg>
              ) : null}
            </span>
            <div className="pl-task__head">
              <span className="pl-task__title">{task.title}</span>
              <span className="pl-tag">
                {SKILL_NAMES[task.skill]} · {TYPE_LABELS[task.task_type]} · {task.minutes} min
                {task.settings.timed ? " · timed" : ""}
              </span>
            </div>
            <p className="pl-task__reason">
              <span className="pl-muted">Why this task: </span>
              {task.reason}
              {task.moved_from ? ` (Moved from ${shortDate(task.moved_from)}.)` : ""}
            </p>
            <div className="pl-task__actions">
              {task.status === "done" ? (
                <span className="pl-done">Done</span>
              ) : link ? (
                <a className="pl-link-btn ui-btn ui-btn--primary ui-btn--sm" href={link}>
                  Start
                </a>
              ) : (
                <>
                  <Button size="sm" disabled>
                    Start
                  </Button>
                  <span className="pl-muted">This practice page is not ready yet.</span>
                </>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
}
