export default function MinesBoard({ safe = [], previous = [], mines = [] }) {
  // Board uses 1–25 positions (engine convention)
  const cells = Array.from({ length: 25 }, (_, i) => i + 1)
  return (
    <div className="mines-board">
      {cells.map((i) => {
        let cls = 'mine-cell'
        if (safe.includes(i)) cls += ' safe'
        else if (mines.includes(i)) cls += ' mine'
        else if (previous.includes(i)) cls += ' prev'
        return (
          <div key={i} className={cls} title={`Tile ${i}`}>
            {i}
          </div>
        )
      })}
    </div>
  )
}
