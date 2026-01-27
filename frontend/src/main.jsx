import React from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App.jsx";
import "antd/dist/reset.css";
import "./styles/theme.css";
import { ThemeProvider } from "./context/ThemeContext.jsx";
import { TimezoneProvider } from "./context/TimezoneContext.jsx";

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <ThemeProvider>
      <TimezoneProvider>
        <BrowserRouter>
          <App />
        </BrowserRouter>
      </TimezoneProvider>
    </ThemeProvider>
  </React.StrictMode>
);
