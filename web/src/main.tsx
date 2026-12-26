import React from "react";
import ReactDOM from "react-dom/client";
import App from "./App";
import { initSkin } from "./skin";
import "./styles.css";
import "./table.css";
import "./skins/pixel.css";
import "./skins/paint.css";
import "./skins/catalogue.css";

initSkin(); // 先于首帧挂 data-skin,避免皮肤闪变

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
