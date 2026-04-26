function formatDate(value) {
  return new Intl.DateTimeFormat("en", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(new Date(value));
}

function FeaturedRepoList({ repositories }) {
  return (
    <section className="panel repo-panel">
      <div className="panel__header">
        <div>
          <p className="eyebrow">Featured Repositories</p>
          <h3>Top repositories used in the evaluation</h3>
        </div>
      </div>

      <div className="repo-list">
        {repositories.map((repository) => (
          <article className="repo-card" key={repository.html_url}>
            <div className="repo-card__top">
              <div>
                <h4>{repository.name}</h4>
                <p>{repository.description || "No repository description provided."}</p>
              </div>
              <a href={repository.html_url} target="_blank" rel="noreferrer">
                View Repo
              </a>
            </div>

            <div className="repo-card__meta">
              <span>{repository.primary_language || "Unspecified language"}</span>
              <span>{repository.stars} stars</span>
              <span>Updated {formatDate(repository.last_updated)}</span>
            </div>

            {repository.readme_excerpt ? (
              <p className="repo-card__excerpt">{repository.readme_excerpt}</p>
            ) : (
              <p className="repo-card__excerpt repo-card__excerpt--muted">
                README content was not available for this repository.
              </p>
            )}
          </article>
        ))}
      </div>
    </section>
  );
}

export default FeaturedRepoList;

