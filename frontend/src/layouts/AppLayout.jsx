import { useEffect, useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { Avatar } from '../components/ui';
import { useAuth } from '../context/AuthContext';

const NAV = [
  { to: '/', label: 'Dashboard', n: '01', end: true },
  { to: '/projects', label: 'Projects', n: '02' },
  { to: '/my-tasks', label: 'My Tasks', n: '03' },
];

export default function AppLayout() {
  const { user, logout } = useAuth();
  const [open, setOpen] = useState(false);
  const location = useLocation();

  useEffect(() => setOpen(false), [location.pathname]);

  return (
    <div className={`shell ${open ? 'shell--nav-open' : ''}`}>
      <header className="topbar">
        <button className="icon-btn topbar__menu" onClick={() => setOpen((o) => !o)} aria-label="Toggle navigation" aria-expanded={open}>
          {open ? '×' : '≡'}
        </button>
        <Brand />
        <Avatar user={user} size="sm" />
      </header>

      <aside className="sidebar" aria-label="Main navigation">
        <Brand />
        <nav className="nav">
          {NAV.map((item) => (
            <NavLink key={item.to} to={item.to} end={item.end} className={({ isActive }) => `nav__item ${isActive ? 'is-active' : ''}`}>
              <span className="nav__n mono">{item.n}</span>
              <span>{item.label}</span>
              <span className="nav__arrow" aria-hidden>→</span>
            </NavLink>
          ))}
        </nav>
        <div className="sidebar__spacer" />
        <div className="me">
          <Avatar user={user} />
          <div className="me__who">
            <b>{user?.name}</b>
            <small>{user?.email}</small>
          </div>
        </div>
        <button className="btn btn--logout" onClick={logout}>Log out ↗</button>
      </aside>
      {open && <div className="scrim" onClick={() => setOpen(false)} aria-hidden />}

      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}

export function Brand() {
  return (
    <div className="brand">
      <span className="brand__mark" aria-hidden><i /><i /><i /></span>
      <span className="brand__name">arth<span>/ledger</span></span>
    </div>
  );
}
