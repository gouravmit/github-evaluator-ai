function InsightColumn({ title, items, tone }) {
  return (
    <section className={`panel insight-panel ${tone}`}>
      <div className="panel__header">
        <p className="eyebrow">{title}</p>
      </div>
      <ul className="insight-list">
        {items.length ? (
          items.map((item) => <li key={item}>{item}</li>)
        ) : (
          <li className="insight-list__empty">No major issues surfaced for this section.</li>
        )}
      </ul>
    </section>
  );
}

export default InsightColumn;

