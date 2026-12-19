import { Button } from "@/components/ui";
import { shortDate, startLink, type PlanTask } from "@/lib/plannerApi";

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
          <li key={task.id} className="pl-task">
            <div className="pl-task__head">
              <span className="pl-task__title">{task.title}</span>
              <span className="pl-tag">
                {TYPE_LABELS[task.task_type]} · {task.minutes} min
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
                <span>Done ✓</span>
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
