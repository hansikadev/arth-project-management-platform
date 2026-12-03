import { Link } from 'react-router-dom';

export default function NotFound() {
  return (
    <div className="notfound">
      <h1>404</h1>
      <p>This page isn't in the ledger.</p>
      <Link to="/" className="btn btn--primary">Back to dashboard</Link>
    </div>
  );
}
