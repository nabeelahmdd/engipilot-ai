import React from "react";
import ReactDOM from "react-dom/client";

import { BrowserRouter } from "react-router";

import App from "@/App";

import "bootstrap-icons/font/bootstrap-icons.css";
import "bootstrap/dist/css/bootstrap.min.css";

import "@/assets/styles/auth.css";
import "@/assets/styles/bootstrap-overrides.css";
import "@/assets/styles/dashboard.css";
import "@/assets/styles/global.css";
import "@/assets/styles/variables.css";

ReactDOM.createRoot(document.getElementById("root")!).render(
  <React.StrictMode>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </React.StrictMode>,
);
