export default function Fairness() {
  return (
    <div>
      <h1 className="page-title">Fairness Verification</h1>
      <div className="card">
        <h2>What Spribe publishes</h2>
        <ul style={{ paddingLeft: '1.2rem', color: 'var(--muted)', fontSize: '0.9rem' }}>
          <li>Server seed committed as SHA-256 before the round</li>
          <li>Combined server + client seed (with nonce) → SHA-512</li>
          <li>Hash converted to decimal, then to mine coordinates</li>
          <li><strong>Exact coordinate mapping is not published</strong></li>
        </ul>
      </div>
      <div className="card">
        <h2>What this tool verifies</h2>
        <ul style={{ paddingLeft: '1.2rem', color: 'var(--muted)', fontSize: '0.9rem' }}>
          <li>SHA-512 of your seeds (configurable combination methods)</li>
          <li>Match against a hash you paste from SportyBet</li>
          <li>Experimental candidate position algorithms vs known completed boards</li>
        </ul>
      </div>
      <div className="alert alert-warning">
        Pre-round board reconstruction is <strong>not possible</strong>: the server seed is revealed only after the round.
      </div>
    </div>
  )
}
