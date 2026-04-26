import { startTransition, useEffect, useMemo, useRef, useState } from "react";
import FeaturedRepoList from "./components/FeaturedRepoList";
import InsightColumn from "./components/InsightColumn";
import ScoreCard from "./components/ScoreCard";
import SignalStrip from "./components/SignalStrip";
import VerdictBadge from "./components/VerdictBadge";
import { evaluateDeveloper } from "./services/api";

const PERSONAS = [
  {
    value: "faang",
    label: "FAANG",
    description: "Bias toward rigor, systems thinking, and maintainability.",
  },
  {
    value: "startup",
    label: "Startup",
    description: "Bias toward shipping speed, demos, and product ownership.",
  },
  {
    value: "ai_lab",
    label: "AI Lab",
    description: "Bias toward experimentation, technical depth, and architecture.",
  },
];

const SCORE_META = [
  { key: "activity", label: "Activity", accent: "#6ae3ff" },
  { key: "project_quality", label: "Project Quality", accent: "#ffb86b" },
  { key: "architecture_depth", label: "Architecture", accent: "#7cff9c" },
  { key: "presentation", label: "Presentation", accent: "#ff6fa8" },
  { key: "community", label: "Community", accent: "#b08cff" },
];

const PROGRESS_STEPS = [
  {
    label: "Fetching",
    detail: "Pulling repositories, languages, and README data from GitHub.",
  },
  {
    label: "Analyzing",
    detail: "Extracting structured signals from the portfolio content.",
  },
  {
    label: "Scoring",
    detail: "Running the persona-aware evaluation and preparing the final report.",
  },
];

function App() {
  const [formState, setFormState] = useState({
    username: "",
    persona: "faang",
  });
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [toast, setToast] = useState(null);
  const [progressStep, setProgressStep] = useState(0);
  const [highlightResult, setHighlightResult] = useState(false);
  const resultRef = useRef(null);

  const personaDescription = useMemo(
    () => PERSONAS.find((persona) => persona.value === formState.persona)?.description,
    [formState.persona],
  );
  const activeProgress = PROGRESS_STEPS[progressStep];

  useEffect(() => {
    if (!loading) {
      setProgressStep(0);
      return undefined;
    }

    setProgressStep(0);
    const intervalId = window.setInterval(() => {
      setProgressStep((current) =>
        current < PROGRESS_STEPS.length - 1 ? current + 1 : current,
      );
    }, 1100);

    return () => {
      window.clearInterval(intervalId);
    };
  }, [loading]);

  useEffect(() => {
    if (!result) {
      return undefined;
    }

    setHighlightResult(true);
    resultRef.current?.scrollIntoView({
      behavior: "smooth",
      block: "start",
    });

    const timeoutId = window.setTimeout(() => {
      setHighlightResult(false);
    }, 2400);

    return () => {
      window.clearTimeout(timeoutId);
    };
  }, [result]);

  useEffect(() => {
    if (!toast) {
      return undefined;
    }

    const timeoutId = window.setTimeout(() => {
      setToast(null);
    }, 3200);

    return () => {
      window.clearTimeout(timeoutId);
    };
  }, [toast]);

  async function handleSubmit(event) {
    event.preventDefault();
    if (loading) {
      return;
    }

    setLoading(true);
    setError("");
    setToast(null);
    setHighlightResult(false);

    const minimumDelay = new Promise((resolve) => {
      window.setTimeout(resolve, 950);
    });

    try {
      const payload = await evaluateDeveloper(formState);
      await minimumDelay;

      startTransition(() => {
        setResult(payload);
      });
      setToast({
        type: "success",
        message: "Report generated successfully.",
      });
    } catch (submissionError) {
      await minimumDelay;
      setError(
        submissionError instanceof Error
          ? submissionError.message
          : "Unable to evaluate this GitHub profile.",
      );
      setToast({
        type: "error",
        message: "Evaluation failed. Check the error details below.",
      });
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="app-shell">
      <div className="ambient ambient--one" />
      <div className="ambient ambient--two" />
      {toast ? (
        <aside className={`toast toast--${toast.type}`} role="status" aria-live="polite">
          {toast.message}
        </aside>
      ) : null}

      <main className="app-container">
        <section className="hero panel">
          <div className="hero__copy">
            <p className="eyebrow">GitHub Evaluator</p>
            <h1>AI-powered developer assessment with a multi-stage evidence pipeline.</h1>
            <p className="hero__description">
              Pull repository metadata from GitHub, convert it into structured signals, run
              persona-aware evaluation with an LLM, and ship a hiring report that is explainable
              enough to use in real workflows.
            </p>
          </div>

          <form className="hero__form" onSubmit={handleSubmit} aria-busy={loading}>
            <label className="field">
              <span>GitHub URL or username</span>
              <input
                type="text"
                placeholder="https://github.com/octocat"
                value={formState.username}
                disabled={loading}
                onChange={(event) =>
                  setFormState((current) => ({
                    ...current,
                    username: event.target.value,
                  }))
                }
              />
            </label>

            <label className="field">
              <span>Hiring persona</span>
              <select
                value={formState.persona}
                disabled={loading}
                onChange={(event) =>
                  setFormState((current) => ({
                    ...current,
                    persona: event.target.value,
                  }))
                }
              >
                {PERSONAS.map((persona) => (
                  <option key={persona.value} value={persona.value}>
                    {persona.label}
                  </option>
                ))}
              </select>
            </label>

            <p className="form-hint">{personaDescription}</p>

            <button className="submit-button" type="submit" disabled={loading}>
              {loading ? "Analyzing GitHub profile..." : "Generate Hiring Report"}
            </button>

            {loading ? (
              <section className="status-panel status-panel--loading" aria-live="polite">
                <div className="status-panel__row">
                  <span className="spinner" aria-hidden="true" />
                  <div>
                    <strong>Analyzing GitHub profile...</strong>
                    <p>{activeProgress.detail}</p>
                  </div>
                </div>

                <div className="progress-track" aria-hidden="true">
                  <div
                    className="progress-track__fill"
                    style={{
                      width: `${((progressStep + 1) / PROGRESS_STEPS.length) * 100}%`,
                    }}
                  />
                </div>

                <div className="progress-steps">
                  {PROGRESS_STEPS.map((step, index) => (
                    <div
                      key={step.label}
                      className={`progress-step ${index <= progressStep ? "is-active" : ""}`}
                    >
                      <span>{step.label}</span>
                    </div>
                  ))}
                </div>
              </section>
            ) : null}

            {error ? (
              <section className="status-panel status-panel--error" role="alert">
                <strong>Unable to generate the report.</strong>
                <p>{error}</p>
              </section>
            ) : null}
          </form>
        </section>

        {result ? (
          <section
            ref={resultRef}
            className={`results ${highlightResult ? "results--highlighted" : ""}`}
          >
            <header className="results__header">
              <div>
                <p className="eyebrow">Developer Report</p>
                <h2>{result.username}</h2>
              </div>
              <p className="results__timestamp">
                Generated {new Date(result.generated_at).toLocaleString()}
              </p>
            </header>

            <VerdictBadge
              verdict={result.evaluation.verdict}
              overallScore={result.evaluation.overall_score}
              confidence={result.evaluation.confidence}
              source={result.evaluation_source}
            />

            <SignalStrip features={result.features} />

            {result.warnings?.length ? (
              <section className="warning-banner panel">
                {result.warnings.map((warning) => (
                  <p key={warning}>{warning}</p>
                ))}
              </section>
            ) : null}

            <section className="score-grid">
              {SCORE_META.map((item, index) => (
                <ScoreCard
                  key={item.key}
                  label={item.label}
                  score={result.evaluation.scores[item.key]}
                  accent={item.accent}
                  index={index}
                />
              ))}
            </section>

            <section className="insight-grid">
              <InsightColumn
                title="Strengths"
                items={result.evaluation.strengths}
                tone="insight-panel--positive"
              />
              <InsightColumn
                title="Red Flags"
                items={result.evaluation.red_flags}
                tone="insight-panel--negative"
              />
              <InsightColumn
                title="Improvement Suggestions"
                items={result.evaluation.improvements}
                tone="insight-panel--neutral"
              />
            </section>

            <FeaturedRepoList repositories={result.featured_repositories} />
          </section>
        ) : (
          <section className="empty-state panel">
            <p className="eyebrow">Awaiting Input</p>
            <h2>Run an evaluation to populate the dashboard.</h2>
            <p>
              The report will summarize structured GitHub signals, LLM scoring, and improvement
              guidance tailored to the selected hiring persona.
            </p>
          </section>
        )}
      </main>
    </div>
  );
}

export default App;
