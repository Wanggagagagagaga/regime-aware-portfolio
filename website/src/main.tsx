import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import Home from "../app/page";
import Report from "../app/report/page";
import "../app/globals.css";

const path = window.location.pathname.replace(/\/+$/, "");
const isReport = path.endsWith("/report");

document.title = isReport
  ? "Full Research Report · Regime-Aware Portfolio"
  : "Regime-Aware Portfolio Research";

createRoot(document.getElementById("root")!).render(
  <StrictMode>{isReport ? <Report /> : <Home />}</StrictMode>,
);
