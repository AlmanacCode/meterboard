export type Provider = {
  slug: string;
  name: string;
  category: "AI" | "Development" | "Cloud" | "Compute" | "Communication" | "Analytics" | "Identity";
  accent: string;
  connection: string;
  access: string;
  description: string;
  setupUrl: string;
};

export const launchProviders: Provider[] = [
  { slug: "openai", name: "OpenAI", category: "AI", accent: "#10a37f", connection: "Admin API key", access: "Organization owner", description: "Usage, cost, hard spend limit, and rate limits", setupUrl: "https://platform.openai.com/settings/organization/admin-keys" },
  { slug: "anthropic", name: "Anthropic", category: "AI", accent: "#d97757", connection: "Admin API key", access: "Organization admin", description: "Usage, cost, spend limits, and rate limits", setupUrl: "https://console.anthropic.com/settings/admin-keys" },
  { slug: "github", name: "GitHub", category: "Development", accent: "#f0f6fc", connection: "GitHub App", access: "Organization owner", description: "Billing usage, budgets, Actions, and Copilot seats", setupUrl: "https://docs.github.com/en/apps/using-github-apps/installing-a-github-app-from-a-third-party" },
  { slug: "vercel", name: "Vercel", category: "Cloud", accent: "#ffffff", connection: "OAuth / token", access: "Team owner", description: "Team, project, bandwidth, function, and build usage", setupUrl: "https://vercel.com/account/settings/tokens" },
  { slug: "supabase", name: "Supabase", category: "Cloud", accent: "#3ecf8e", connection: "OAuth / token", access: "Organization member", description: "Projects, compute add-ons, entitlements, and usage", setupUrl: "https://supabase.com/dashboard/account/tokens" },
  { slug: "modal", name: "Modal", category: "Compute", accent: "#8b7cff", connection: "Token pair", access: "Workspace owner or manager", description: "Compute, billing reports, adjustments, and budgets", setupUrl: "https://modal.com/settings" },
  { slug: "render", name: "Render", category: "Cloud", accent: "#46e3b7", connection: "API key", access: "Workspace member", description: "Services, bandwidth, disk, and operational health", setupUrl: "https://dashboard.render.com/u/settings?add-api-key" },
  { slug: "resend", name: "Resend", category: "Communication", accent: "#e2e8f0", connection: "OAuth / API key", access: "Workspace admin", description: "Email activity, quota headers, and delivery", setupUrl: "https://resend.com/api-keys" },
  { slug: "posthog", name: "PostHog", category: "Analytics", accent: "#f9bd2b", connection: "OAuth / personal key", access: "Project member", description: "Members and supported AI or Desktop quota state", setupUrl: "https://app.posthog.com/settings/user-api-keys" },
  { slug: "workos", name: "WorkOS", category: "Identity", accent: "#8b5cf6", connection: "Secret key", access: "Environment developer", description: "Users, organizations, invitations, and API limits", setupUrl: "https://dashboard.workos.com/api-keys" },
];
