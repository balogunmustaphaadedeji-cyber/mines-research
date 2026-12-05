export default function MinesBoard({ minePositions = [], highlightExact = false, title }) {
  const mines = new Set(minePositions || [])
  return (
    <div className="board-wrap">
      {title && <div className="text-muted" style={{ fontSize: '0.8rem' }}>{title}</div>}
      <div className="board-grid">
        {Array.from({ length: 25 }, (_, i) => {
          const pos = i + 1
          const isMine = mines.has(pos)
          // Never paint green "safe" for unverified research output.
          // Only show red-ish for predicted mines when we want to visualise a candidate,
          // still labelled UNVERIFIED in the parent UI.
          const cls = isMine ? 'tile mine' : 'tile unknown'
          return (
            <div key={pos} className={cls} title={`Pos ${pos}`}>
              {isMine ? 'M' : pos}
            </div>
          )
        })}
      </div>
      <div className="legend">
        <span><span className="dot dot-mine" /> Predicted mine (UNVERIFIED)</span>
        <span><span className="dot dot-unknown" /> Other</span>
      </div>
    </div>
  )
}
