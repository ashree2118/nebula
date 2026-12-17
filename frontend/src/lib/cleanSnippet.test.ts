import { describe, expect, it } from "vitest";
import { cleanSnippet } from "./cleanSnippet";

describe("cleanSnippet", () => {
  it("strips markdown headings, html comments and ellipsis fragments", () => {
    const raw = "# Revel Systems\n## Total Raised\n\n$170.8M [...] Unatt <!--THE END--> - Location Alpharetta";
    const out = cleanSnippet(raw);
    expect(out).not.toMatch(/#|<!--|-->|\[\.\.\.\]/);
    expect(out).toContain("Revel Systems");
    expect(out).toContain("$170.8M");
  });

  it("turns table markup into readable text", () => {
    const out = cleanSnippet("| Round | Date |\n|---|---|\n| Series B | May 2024 |");
    expect(out).not.toContain("|---");
    expect(out).toContain("Series B");
    expect(out).toContain("May 2024");
  });

  it("keeps link text and drops the url syntax", () => {
    expect(cleanSnippet("See [the press release](https://x.com/a) now")).toBe("See the press release now");
  });

  it("hides emails and phone numbers, including partially masked ones", () => {
    const out = cleanSnippet("Email : ma\\\\\\\\@revelsystems.com Phone Number : (404) 386-\\\\\\\\ Company Phone : (833) 437-1234");
    expect(out).not.toMatch(/@revelsystems|\(404\)|\(833\)|386-|437-/);
    expect(out).toContain("[contact details hidden]");
  });

  it("does not mistake an @handle for an email", () => {
    expect(cleanSnippet("hiring via @greenhouse today")).toBe("hiring via @greenhouse today");
  });

  it("collapses whitespace and shortens long text at a word boundary", () => {
    const out = cleanSnippet("word ".repeat(200), 100);
    expect(out.length).toBeLessThanOrEqual(101);
    expect(out.endsWith("…")).toBe(true);
    expect(out).not.toMatch(/\s{2,}/);
  });
});
