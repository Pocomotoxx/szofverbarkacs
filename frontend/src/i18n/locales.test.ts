import en from "./locales/en.json";
import hu from "./locales/hu.json";

function keys(obj: Record<string, unknown>, prefix = ""): string[] {
  return Object.entries(obj).flatMap(([k, v]) =>
    typeof v === "object" && v !== null
      ? keys(v as Record<string, unknown>, `${prefix}${k}.`)
      : [`${prefix}${k}`],
  );
}

describe("locales", () => {
  it("en and hu define exactly the same keys", () => {
    expect(keys(hu).sort()).toEqual(keys(en).sort());
  });

  it("no translation is empty", () => {
    for (const locale of [en, hu]) {
      const flat = JSON.stringify(locale);
      expect(flat).not.toContain('""');
    }
  });
});
