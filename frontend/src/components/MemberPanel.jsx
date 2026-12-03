import { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import useDebounce from '../hooks/useDebounce';
import { projectService } from '../services/projectService';
import { userService } from '../services/userService';
import { getErrorMessage } from '../utils/errors';
import { formatDate } from '../utils/format';
import { validateEmail } from '../utils/validators';
import { Avatar, ConfirmDialog, Spinner } from './ui';

export default function MemberPanel({ project, onChanged }) {
  const { user } = useAuth();
  const toast = useToast();
  const canManage = project.permissions.can_manage_members;
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [suggestions, setSuggestions] = useState([]);
  const [removing, setRemoving] = useState(null);
  const [removeBusy, setRemoveBusy] = useState(false);
  const query = useDebounce(email, 250);

  const memberIds = new Set(project.members.map((m) => m.user.id));

  useEffect(() => {
    let cancelled = false;
    if (!canManage || query.trim().length < 2) { setSuggestions([]); return undefined; }
    userService.search(query.trim())
      .then((users) => !cancelled && setSuggestions(users.filter((u) => !memberIds.has(u.id))))
      .catch(() => !cancelled && setSuggestions([]));
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [query, canManage, project.members.length]);

  const add = async (e, overrideEmail) => {
    e?.preventDefault();
    const target = (overrideEmail || email).trim();
    const v = validateEmail(target);
    if (v) { setError(v); return; }
    setBusy(true); setError('');
    try {
      const m = await projectService.addMember(project.id, target);
      toast.success(`${m.user.name} joined the project`);
      setEmail(''); setSuggestions([]);
      onChanged();
    } catch (err) {
      setError(getErrorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  const confirmRemove = async () => {
    setRemoveBusy(true);
    try {
      const res = await projectService.removeMember(project.id, removing.user.id);
      const self = removing.user.id === user.id;
      toast.success(self ? 'You left the project' : `${removing.user.name} was removed` +
        (res.unassigned_task_count ? ` · ${res.unassigned_task_count} open task(s) unassigned` : ''));
      setRemoving(null);
      onChanged(self);
    } catch (err) {
      toast.error(getErrorMessage(err));
      setRemoveBusy(false);
      setRemoving(null);
    } finally {
      setRemoveBusy(false);
    }
  };

  return (
    <div className="members">
      {canManage ? (
        <form className="members__add" onSubmit={add} noValidate>
          <div className="members__input">
            <input type="email" placeholder="Add a teammate by email or name…" value={email}
              onChange={(e) => { setEmail(e.target.value); setError(''); }} aria-label="Member email" autoComplete="off" />
            {suggestions.length > 0 && (
              <ul className="suggest" role="listbox">
                {suggestions.map((u) => (
                  <li key={u.id}>
                    <button type="button" onClick={() => add(null, u.email)}>
                      <Avatar user={u} size="sm" /> <span><b>{u.name}</b><small>{u.email}</small></span>
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
          <button className="btn btn--primary" disabled={busy}>{busy ? <Spinner /> : 'Add member'}</button>
          {error && <p className="field__error members__err" role="alert">{error}</p>}
        </form>
      ) : (
        <p className="note">Only the project owner can add or remove members.</p>
      )}

      <ul className="members__list">
        {project.members.map((m) => {
          const self = m.user.id === user.id;
          const canRemove = !m.is_owner && (canManage || self);
          return (
            <li key={m.user.id} className="member">
              <Avatar user={m.user} />
              <div className="member__who">
                <b>{m.user.name} {self && <span className="tag">You</span>} {m.is_owner && <span className="tag tag--ink">Owner</span>}</b>
                <small>{m.user.email}</small>
              </div>
              <span className="mono muted member__since">since {formatDate(m.joined_at)}</span>
              {canRemove && (
                <button className="btn btn--ghost btn--sm" onClick={() => setRemoving(m)}>{self ? 'Leave' : 'Remove'}</button>
              )}
            </li>
          );
        })}
      </ul>

      {removing && (
        <ConfirmDialog
          title={removing.user.id === user.id ? 'Leave this project?' : `Remove ${removing.user.name}?`}
          message="Their open (Todo / In Progress) tasks in this project will become unassigned. Completed tasks keep their history."
          confirmLabel={removing.user.id === user.id ? 'Leave project' : 'Remove member'}
          busy={removeBusy}
          onConfirm={confirmRemove}
          onCancel={() => setRemoving(null)}
        />
      )}
    </div>
  );
}
