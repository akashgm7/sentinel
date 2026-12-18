import { it, expect } from "vitest";
import { renderToStaticMarkup } from "react-dom/server";
import { Badge, percentile } from "./dashboard";
it("renders the actual resolution state", () =>
  expect(renderToStaticMarkup(<Badge label="Resolved" />)).toContain(
    ">Resolved<",
  ));
it("uses nearest rank for P95", () =>
  expect(percentile([3, 17, 8, 2, 12], 0.95)).toBe(17));
