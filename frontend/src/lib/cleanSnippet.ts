const HIDDEN = "[contact details hidden]";

/**
 * Readable version of scraped evidence text, for display only. Stored evidence is never changed,
 * so citations and the draft checks still see the original. Also hides emails and phone numbers,
 * which data-broker pages in search results often include.
 */
export function cleanSnippet(raw: string, max = 320): string {
  let t = raw
    .replace(/<!--[\s\S]*?-->/g, " ")
    .replace(/!\[[^\]]*\]\([^)]*\)/g, " ")
    .replace(/\[([^\]]+)\]\([^)]*\)/g, "$1")
    .replace(/\[\s*\.\.\.\s*\]/g, " … ")
    .replace(/^\s*\|?[\s:|-]{3,}\|?\s*$/gm, " ")
    .replace(/^\s*#{1,6}\s+/gm, "")
    .replace(/\s#{1,6}\s+/g, " · ")
    .replace(/\s*\|\s*/g, " · ")
    .replace(/[*_`]{1,3}/g, "")
    .replace(/[\w.+\\-]+@[\w-]+\.[\w.-]+/g, HIDDEN)
    .replace(/\(?\d{3}\)?[\s.-]+\d{3}-\S*/g, HIDDEN)
    .replace(/(\[contact details hidden\]\s*){2,}/g, HIDDEN + " ")
    .replace(/\s+/g, " ")
    .replace(/^[\s·]+|[\s·]+$/g, "");
  if (t.length > max) {
    t = t.slice(0, max);
    t = t.slice(0, Math.max(t.lastIndexOf(" "), max / 2)).replace(/[\s,;:·-]+$/, "") + "…";
  }
  return t;
}
