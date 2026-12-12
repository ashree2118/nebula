import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { DraftEditor } from "./DraftEditor";
import type { DraftOut } from "@/lib/api";

const draft = (status: DraftOut["status"] = "pending_review"): DraftOut => ({
  id: "d1", prospect_id: "p1", version: 1, subject: "Hello", body: "Original body text",
  cited_evidence_ids: ["e1"], status, created_at: "2026-12-12T00:00:00Z",
});

const handlers = () => ({
  onSave: vi.fn().mockResolvedValue(undefined),
  onApprove: vi.fn().mockResolvedValue(undefined),
  onReject: vi.fn().mockResolvedValue(undefined),
  onMarkSent: vi.fn().mockResolvedValue(undefined),
});

describe("DraftEditor", () => {
  it("save_sends_edited_text", async () => {
    const h = handlers();
    render(<DraftEditor draft={draft()} {...h} />);
    const body = screen.getByLabelText("Body");
    await userEvent.clear(body);
    await userEvent.type(body, "Edited body");
    await userEvent.click(screen.getByRole("button", { name: "Save edits" }));
    expect(h.onSave).toHaveBeenCalledWith("Hello", "Edited body");
  });

  it("approve_requires_confirmation_click", async () => {
    const h = handlers();
    render(<DraftEditor draft={draft()} {...h} />);
    await userEvent.click(screen.getByRole("button", { name: "Approve" }));
    expect(h.onApprove).not.toHaveBeenCalled();
    await userEvent.click(screen.getByRole("button", { name: "Confirm approve" }));
    expect(h.onApprove).toHaveBeenCalledTimes(1);
  });

  it("unsaved_edits_are_saved_before_approve", async () => {
    const h = handlers();
    render(<DraftEditor draft={draft()} {...h} />);
    await userEvent.type(screen.getByLabelText("Body"), "!");
    await userEvent.click(screen.getByRole("button", { name: "Approve" }));
    await userEvent.click(screen.getByRole("button", { name: "Confirm approve" }));
    expect(h.onSave).toHaveBeenCalledWith("Hello", "Original body text!");
    expect(h.onApprove).toHaveBeenCalled();
  });

  it("controls_disabled_when_status_not_pending_review", () => {
    render(<DraftEditor draft={draft("approved")} {...handlers()} />);
    expect(screen.getByLabelText("Body")).toBeDisabled();
    expect(screen.queryByRole("button", { name: "Approve" })).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Save edits" })).not.toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Mark as sent" })).toBeEnabled();
  });
});
