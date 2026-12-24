import { expect, test } from "bun:test";
import { drawn, fitScale } from "./pdf.ts";

test("pages fit the viewer without cropping on either axis", () => {
  expect(fitScale({ width: 960, height: 540 }, { width: 480, height: 1000 })).toBe(0.5);
  expect(fitScale({ width: 612, height: 792 }, { width: 1200, height: 396 })).toBe(0.5);
});

test("a cancelled drawing is fine and any other failure is reported", async () => {
  const failure = (name: string) => Promise.reject(Object.assign(new Error(name), { name }));
  await expect(drawn({ promise: failure("RenderingCancelledException") })).resolves.toBeUndefined();
  await expect(drawn({ promise: failure("FormatError") })).rejects.toThrow("FormatError");
});
