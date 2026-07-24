import { copyFile, mkdir } from "node:fs/promises";

await mkdir(new URL("../dist/report/", import.meta.url), { recursive: true });
await copyFile(
  new URL("../dist/index.html", import.meta.url),
  new URL("../dist/report/index.html", import.meta.url),
);
