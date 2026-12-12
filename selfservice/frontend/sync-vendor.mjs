import { cpSync, mkdirSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const here = dirname(fileURLToPath(import.meta.url));
const modules = join(here, "node_modules");
const staticDir = join(here, "..", "app", "static", "vendor");

const files = [
  [join(modules, "bootstrap", "dist", "css", "bootstrap.min.css"), join(staticDir, "bootstrap", "css", "bootstrap.min.css")],
  [join(modules, "bootstrap", "dist", "js", "bootstrap.bundle.min.js"), join(staticDir, "bootstrap", "js", "bootstrap.bundle.min.js")],
  [join(modules, "bootstrap-icons", "font", "bootstrap-icons.min.css"), join(staticDir, "bootstrap-icons", "bootstrap-icons.min.css")],
  [join(modules, "bootstrap-icons", "font", "fonts", "bootstrap-icons.woff"), join(staticDir, "bootstrap-icons", "fonts", "bootstrap-icons.woff")],
  [join(modules, "bootstrap-icons", "font", "fonts", "bootstrap-icons.woff2"), join(staticDir, "bootstrap-icons", "fonts", "bootstrap-icons.woff2")],
];

for (const [source, destination] of files) {
  mkdirSync(dirname(destination), { recursive: true });
  cpSync(source, destination);
}
