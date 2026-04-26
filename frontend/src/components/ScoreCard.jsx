function ScoreCard({ label, score, accent, index }) {
  return (
    <article
      className="score-card"
      style={{
        "--accent": accent,
        "--delay": `${index * 90}ms`,
      }}
    >
      <div className="score-card__label">{label}</div>
      <div className="score-card__value">{score.toFixed(1)}</div>
      <div className="score-card__meter">
        <div
          className="score-card__meter-fill"
          style={{ width: `${Math.min(100, Math.max(0, score * 10))}%` }}
        />
      </div>
    </article>
  );
}

export default ScoreCard;

