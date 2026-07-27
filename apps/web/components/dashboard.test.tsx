import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Dashboard } from "@/components/dashboard";
import { launchProviders } from "@/lib/providers";


describe("dashboard", () => {
  it("shows the complete ten-provider connection catalog", () => {
    render(<Dashboard providers={launchProviders} />);

    expect(screen.getByRole("heading", { name: "Your software runway" })).toBeInTheDocument();
    expect(
      screen.getAllByRole("button", {
        name: /^View (OpenAI|Anthropic|GitHub|Vercel|Supabase|Modal|Render|Resend|PostHog|WorkOS) setup instructions$/,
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
    expect(screen.getAllByText("Sample data")).toHaveLength(7);
    expect(screen.queryByText("Alerts")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Notifications" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "View all" })).not.toBeInTheDocument();
  });

  it("opens setup instructions without claiming to connect an account", () => {
    render(<Dashboard providers={launchProviders} />);

    fireEvent.click(
      screen.getByRole("button", { name: "View OpenAI setup instructions" }),
    );

    const dialog = screen.getByRole("dialog", { name: "Set up OpenAI" });
    expect(within(dialog).getByText(/no credentials are collected/i)).toBeInTheDocument();
    expect(
      within(dialog).getByRole("link", { name: /view official setup instructions/i }),
    ).toHaveAttribute("href", "https://platform.openai.com/settings/organization/admin-keys");
  });
});
