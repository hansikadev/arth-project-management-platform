import { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import ProjectCard from '../components/ProjectCard';
import ProjectForm from '../components/ProjectForm';
import { EmptyState, ErrorState, Loader, Modal } from '../components/ui';
import { useToast } from '../context/ToastContext';
import useApi from '../hooks/useApi';
import useDebounce from '../hooks/useDebounce';
import { projectService } from '../services/projectService';
import { getErrorMessage } from '../utils/errors';

export default function Projects() {
  const toast = useToast();
  const navigate = useNavigate();
  const [params, setParams] = useSearchParams();
  const [search, setSearch] = useState('');
  const [scope, setScope] = useState('all');
  const debounced = useDebounce(search);
  const creating = params.get('new') === '1';
  const { data, loading, error, reload } = useApi(() => projectService.list(debounced), [debounced]);

  const setCreating = (on) => setParams(on ? { new: '1' } : {}, { replace: true });
  useEffect(() => { document.title = 'Projects — ARTH'; }, []);

  const projects = (data || []).filter((p) => scope === 'all' || (scope === 'owned' ? p.is_owner : !p.is_owner));

  const create = async (payload) => {
    const project = await projectService.create(payload);
    toast.success(`Project “${project.name}” created`);
    setCreating(false);
    navigate(`/projects/${project.id}`);
  };

  return (
    <div className="page">
      <header className="page-head">
        <div>
          <span className="kicker">Workspace</span>
          <h1>Projects</h1>
        </div>
        <button className="btn btn--primary" onClick={() => setCreating(true)}>＋ New project</button>
      </header>

      <div className="filters">
        <label className="search">
          <span aria-hidden>⌕</span>
          <input type="search" placeholder="Search projects…" value={search} onChange={(e) => setSearch(e.target.value)} aria-label="Search projects" />
        </label>
        <div className="seg" role="tablist" aria-label="Project scope">
          {[['all', 'All'], ['owned', 'Owned by me'], ['shared', 'Shared with me']].map(([k, label]) => (
            <button key={k} role="tab" aria-selected={scope === k} className={scope === k ? 'is-active' : ''} onClick={() => setScope(k)}>{label}</button>
          ))}
        </div>
      </div>

      {loading && !data && <Loader label="Loading projects…" />}
      {error && <ErrorState message={getErrorMessage(error)} onRetry={reload} />}
      {data && projects.length === 0 && (
        search || scope !== 'all' ? (
          <EmptyState title="No matching projects" glyph="⌕">Try a different search or scope.</EmptyState>
        ) : (
          <EmptyState title="No projects yet" glyph="＋"
            action={<button className="btn btn--primary" onClick={() => setCreating(true)}>Create a project</button>}>
            Projects you create or are added to will show up here.
          </EmptyState>
        )
      )}
      {projects.length > 0 && <div className="pgrid">{projects.map((p) => <ProjectCard key={p.id} project={p} />)}</div>}

      {creating && (
        <Modal title="New project" kicker="Create" onClose={() => setCreating(false)}>
          <ProjectForm onSubmit={create} onCancel={() => setCreating(false)} />
        </Modal>
      )}
    </div>
  );
}
