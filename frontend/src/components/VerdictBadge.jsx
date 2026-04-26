const VERDICT_META = {
  HIRE: {
    label: "Strong Hire Signal",
    tone: "is-hire",
  },
  MAYBE: {
    label: "Needs More Evidence",
    tone: "is-maybe",
  },
  NO: {
    label: "Not Ready Yet",
    tone: "is-no",
  },
};

function VerdictBadge({ verdict, overallScore, confidence, source }) {
  const meta = VERDICT_META[verdict] ?? VERDICT_META.MAYBE;

  return (
    <section className={`verdict-card ${meta.tone}`}>
      <div>
        <p className="eyebrow">Assessment Verdict</p>
        <div className="verdict-card__headline">
          <span className="verdict-card__label">{verdict}</span>
          <span className="verdict-card__subtitle">{meta.label}</span>
        </div>
      </div>

      <div className="verdict-card__stats">
        <div>
          <span className="verdict-card__stat-label">Overall</span>
          <strong>{overallScore.toFixed(1)}/10</strong>
        </div>
        <div>
          <span className="verdict-card__stat-label">Confidence</span>
          <strong>{Math.round(confidence * 100)}%</strong>
        </div>
        <div>
          <span className="verdict-card__stat-label">Source</span>
          <strong>{source === "llm" ? "LLM" : "Fallback"}</strong>
        </div>
      </div>
    </section>
  );
}

export default VerdictBadge;

