import { Link } from 'react-router-dom';
import { formatDate, pad, swatch } from '../utils/format';
import { Avatar } from './ui';

export default function ProjectCard({ project }) {
  const done = project.task_count - project.open_task_count;
  const pct = project.task_count ? Math.round((done / project.task_count) * 100) : 0;
  return (
    <Link to={`/projects/${project.id}`} className="pcard">
      <div className="pcard__band" style={{ background: swatch(project.id) }}>
        <span className="mono">P-{pad(project.id, 3)}</span>
        {project.is_owner && <span className="tag tag--ink">Owner</span>}
      </div>
      <div className="pcard__body">
        <h3>{project.name}</h3>
        <p className="pcard__desc">{project.description || <em>No description</em>}</p>
        <div className="pcard__progress" aria-label={`${pct}% complete`}>
          <div className="pcard__bar"><span style={{ width: `${pct}%` }} /></div>
          <span className="mono">{pct}%</span>
        </div>
        <dl className="pcard__meta">
          <div><dt>Tasks</dt><dd>{project.task_count}</dd></div>
          <div><dt>Open</dt><dd>{project.open_task_count}</dd></div>
          <div><dt>Members</dt><dd>{project.member_count}</dd></div>
        </dl>
      </div>
      <footer className="pcard__foot">
        <span className="pcard__owner"><Avatar user={project.owner} size="sm" /> {project.owner.name}</span>
        <span className="mono muted">{formatDate(project.created_at)}</span>
      </footer>
    </Link>
  );
}
