import { Brand } from './AppLayout';

export default function AuthLayout({ children, title, subtitle }) {
  return (
    <div className="auth">
      <section className="auth__poster" aria-hidden>
        <Brand />
        <div className="poster">
          <h1>Plan<span className="dot">.</span><br />Ship<span className="dot dot--lime">.</span><br />Repeat<span className="dot dot--blue">.</span></h1>
          <p>A ledger for your team's work. Projects, tasks and a board that knows who is allowed to move what.</p>
        </div>
        <div className="poster__tickets">
          <div className="mini-ticket mini-ticket--high"><span className="mono">ARTH-12</span><b>Ship onboarding flow</b></div>
          <div className="mini-ticket mini-ticket--med"><span className="mono">ARTH-07</span><b>Review PBAC policies</b></div>
          <div className="mini-ticket mini-ticket--low"><span className="mono">ARTH-03</span><b>Write the README</b></div>
        </div>
      </section>
      <section className="auth__panel">
        <div className="auth__card">
          <span className="kicker">{subtitle}</span>
          <h2>{title}</h2>
          {children}
        </div>
      </section>
    </div>
  );
}
