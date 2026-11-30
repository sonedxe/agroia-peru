import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import "./index.css";
import { FlujoProvider } from "./flujo";
import App from "./App";
import Inicio from "./pages/Inicio";
import Cultivo from "./pages/Cultivo";
import Precios from "./pages/Precios";
import Grupos from "./pages/Grupos";
import Hojas from "./pages/Hojas";
import Resumen from "./pages/Resumen";
import Historial from "./pages/Historial";
import NotFound from "./pages/NotFound";

export default function Root() {
  return (
    <FlujoProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<App />}>
            <Route index element={<Inicio />} />
            <Route path="cultivo" element={<Cultivo />} />
            <Route path="precios" element={<Precios />} />
            <Route path="grupos" element={<Grupos />} />
            <Route path="hojas" element={<Hojas />} />
            <Route path="resumen" element={<Resumen />} />
            <Route path="historial" element={<Historial />} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </FlujoProvider>
  );
}

createRoot(document.getElementById("root")).render(
  <StrictMode>
    <Root />
  </StrictMode>
);
