const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") ?? "http://localhost:8000";

export function normalizeGitHubUsername(input) {
  const value = input.trim();

  if (!value) {
    throw new Error("Enter a GitHub username or profile URL.");
  }

  if (!value.startsWith("http://") && !value.startsWith("https://")) {
    return value.replace(/^@/, "");
  }

  let parsed;
  try {
    parsed = new URL(value);
  } catch {
    throw new Error("Enter a valid GitHub profile URL.");
  }

  if (!parsed.hostname.toLowerCase().includes("github.com")) {
    throw new Error("The URL must point to github.com.");
  }

  const [username] = parsed.pathname.split("/").filter(Boolean);
  if (!username) {
    throw new Error("The GitHub URL must include a username.");
  }

  return username;
}

export async function evaluateDeveloper({ username, persona }) {
  let response;

  try {
    response = await fetch(`${API_BASE_URL}/evaluate`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        username: normalizeGitHubUsername(username),
        persona,
      }),
    });
  } catch {
    throw new Error(
      "Unable to reach the backend. Make sure the FastAPI server is running on http://localhost:8000.",
    );
  }

  const rawText = await response.text();
  let payload = null;

  if (rawText) {
    try {
      payload = JSON.parse(rawText);
    } catch {
      payload = null;
    }
  }

  if (!response.ok) {
    throw new Error(payload?.detail || rawText.trim() || "Unable to evaluate this GitHub profile.");
  }

  if (!payload) {
    throw new Error("Backend returned an unreadable response.");
  }

  return payload;
}
