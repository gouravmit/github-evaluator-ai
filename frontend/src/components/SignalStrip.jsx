function SignalStrip({ features }) {
  const items = [
    `${features.repo_count} repos`,
    `${features.avg_stars.toFixed(1)} avg stars`,
    `${Math.round(features.readme_presence_ratio * 100)}% README coverage`,
    `${Math.round(features.recent_activity_ratio * 100)}% recently active`,
    features.top_languages.length
      ? `Top languages: ${features.top_languages.slice(0, 3).join(", ")}`
      : "Top languages unavailable",
  ];

  return (
    <section className="signal-strip">
      {items.map((item) => (
        <span key={item} className="signal-chip">
          {item}
        </span>
      ))}
    </section>
  );
}

export default SignalStrip;

