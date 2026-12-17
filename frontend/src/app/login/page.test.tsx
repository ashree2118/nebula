import { render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError } from "@/lib/api";
import LoginPage from "./page";

const replace = vi.fn();
const login = vi.fn();
vi.mock("next/navigation", () => ({ useRouter: () => ({ replace }) }));
vi.mock("@/lib/api", async (orig) => ({ ...(await orig<typeof import("@/lib/api")>()), login: (...a: unknown[]) => login(...a) }));

beforeEach(() => {
  replace.mockClear();
  login.mockReset();
});

describe("LoginPage", () => {
  it("signs straight in when the server does not require a password", async () => {
    login.mockResolvedValue(undefined);
    render(<LoginPage />);
    await waitFor(() => expect(replace).toHaveBeenCalledWith("/campaigns"));
    expect(login).toHaveBeenCalledWith("");
    expect(screen.queryByLabelText(/password/i)).toBeNull();
  });

  it("shows the password form when the server asks for one", async () => {
    login.mockRejectedValue(new ApiError(401, "Wrong password"));
    render(<LoginPage />);
    expect(await screen.findByLabelText(/password/i)).toBeInTheDocument();
    expect(replace).not.toHaveBeenCalled();
  });

  it("shows a retry option when the server cannot be reached", async () => {
    login.mockRejectedValue(new ApiError(0, "Could not reach the server."));
    render(<LoginPage />);
    expect(await screen.findByText(/could not reach the server/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /try again/i })).toBeInTheDocument();
  });
});
