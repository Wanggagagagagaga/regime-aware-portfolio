import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import Home from "../app/page";
import Report from "../app/report/page";
import { LocalizedPage } from "./localization";
import "../app/globals.css";

const path = window.location.pathname.replace(/\/+$/, "");
const isReport = path.endsWith("/report");
const isChinese = path.includes("/zh");

document.documentElement.lang = isChinese ? "zh-CN" : "en";
document.title = isChinese
  ? (isReport ? "完整研究报告 · 宏观状态感知组合" : "宏观状态感知多资产组合研究")
  : (isReport ? "Full Research Report · Regime-Aware Portfolio" : "Regime-Aware Portfolio Research");

createRoot(document.getElementById("root")!).render(
  <StrictMode><LocalizedPage chinese={isChinese}>{isReport ? <Report /> : <Home />}</LocalizedPage></StrictMode>,
);
