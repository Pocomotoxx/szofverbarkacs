import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, vi } from "vitest";

import { App } from "../App";
import { api, tokenStore } from "../api-client/client";
import i18n from "../i18n";

const order = {
  id: "11111111-1111-1111-1111-111111111111",
  tenant_id: "22222222-2222-2222-2222-222222222222",
  repo_id: "33333333-3333-3333-3333-333333333333",
  number: 7,
  title: "Fix RLS gap",
  description: "",
  origin_key: null,
  state: "waiting_review",
  result: null,
  created_at: "2026-12-15T10:00:00Z",
};

function mockOrders(status: number, data?: unknown) {
  return vi.spyOn(api, "GET").mockResolvedValue({ data, response: { status } } as never);
}

afterEach(async () => {
  vi.restoreAllMocks();
  tokenStore.clear();
  await i18n.changeLanguage("en");
});

describe("WorkOrdersPage", () => {
  it("asks for a token when signed out", () => {
    render(<App />);
    expect(screen.getByText(/Enter an API token/)).toBeInTheDocument();
  });

  it("lists orders and switches the UI to Hungarian", async () => {
    tokenStore.set("t");
    mockOrders(200, [order]);
    render(<App />);

    expect(await screen.findByText("Fix RLS gap")).toBeInTheDocument();
    expect(screen.getAllByText("Waiting for review").length).toBeGreaterThan(0);

    await userEvent.click(screen.getByRole("button", { name: "HU" }));

    expect(await screen.findByRole("heading", { name: "Munkarendek" })).toBeInTheDocument();
    expect(screen.getAllByText("Átvizsgálásra vár").length).toBeGreaterThan(0);
  });

  it("shows a translated error on 401", async () => {
    tokenStore.set("bad");
    mockOrders(401);
    render(<App />);
    expect(await screen.findByRole("alert")).toHaveTextContent("The token is invalid or expired.");
  });
});
