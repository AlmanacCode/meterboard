import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Dashboard } from "@/components/dashboard";
import { launchProviders } from "@/lib/providers";


describe("dashboard", () => {
  it("shows the complete ten-provider connection catalog", () => {
    render(<Dashboard providers={launchProviders} />);

    expect(screen.getByRole("heading", { name: "Your software runway" })).toBeInTheDocument();
    expect(
      screen.getAllByRole("button", {
        name: /^Connect (OpenAI|Anthropic|GitHub|Vercel|Supabase|Modal|Render|Resend|PostHog|WorkOS)$/,
      }),
    ).toHaveLength(10);
    for (const provider of launchProviders) {
      expect(
        screen.getByRole("heading", { name: provider.name, level: 3 }),
      ).toBeInTheDocument();
    }
  });

  it("explains that provider truth and estimates are different", () => {
    render(<Dashboard providers={launchProviders} />);

    expect(screen.getByText(/provider-reported/i)).toBeInTheDocument();
    expect(screen.getByText(/never invents a balance/i)).toBeInTheDocument();
  });
});
