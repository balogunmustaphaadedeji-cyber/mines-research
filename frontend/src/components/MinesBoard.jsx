export default function MinesBoard({ highlighted = [], minePositions = [], title }) {
  const marks = new Set([...(highlighted || []), ...(minePositions || [])])
  return (
    <div className="board-wrap">
      {title && <div className="text-muted" style={{ fontSize: '0.8rem' }}>{title}</div>}
      <div className="board-grid">
        {Array.from({ length: 25 }, (_, i) => {
          const pos = i + 1
          const isMark = marks.has(pos)
          return (
            <div key={pos} className={isMark ? 'tile mine' : 'tile unknown'} title={`Pos ${pos}`}>
              {isMark ? '★' : pos}
            </div>
          )
        })}
      </div>
      <div className="legend">
        <span><span className="dot dot-mine" /> Suggested safe candidate (EXPERIMENTAL)</span>
        <span><span className="dot dot-unknown" /> Other</span>
      </div>
    </div>
  )
}
