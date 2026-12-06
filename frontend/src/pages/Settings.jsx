export default function Settings() {
  return (
    <div>
      <h1 style={{ fontSize: '1.3rem', marginBottom: '0.9rem' }}>Settings</h1>
      <div className="card">
        <h2>API</h2>
        <p className="text-muted" style={{ fontSize: '0.88rem' }}>
          Frontend uses relative <code>/api</code> routes. In local dev Vite proxies to port 8000.
          On Render, FastAPI serves both API and the built SPA from one service.
        </p>
      </div>
      <div className="card">
        <h2>Security</h2>
        <ul style={{ paddingLeft: '1.2rem', fontSize: '0.88rem', color: 'var(--muted)' }}>
          <li>Seeds stay on your infrastructure (local or your Render service).</li>
          <li>No SportyBet credentials are requested.</li>
          <li>No automatic betting.</li>
        </ul>
      </div>
      <div className="card">
        <h2>About</h2>
        <p style={{ fontSize: '0.88rem' }}>
          Mines Research v1.0 – research tool for documented Spribe/SportyBet hash steps and
          candidate board algorithms. No board algorithm is verified.
        </p>
      </div>
    </div>
  )
}
