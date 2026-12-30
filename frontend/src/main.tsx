import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { createHashRouter, Navigate, RouterProvider } from "react-router-dom";
import { NewProfileProvider } from "./components/NewProfile";
import { Shell } from "./components/Shell";
import { ToastProvider } from "./components/Toasts";
import { AnalyzerPage } from "./pages/AnalyzerPage";
import { DashboardPage } from "./pages/DashboardPage";
import { EditorPage } from "./pages/EditorPage";
import { LibraryPage } from "./pages/LibraryPage";
import { SettingsPage } from "./pages/SettingsPage";
import "./styles.css";

// "always": a API é local, então funciona mesmo com o PC sem internet.
const client = new QueryClient({
  defaultOptions: {
    queries: { retry: 1, networkMode: "always" },
    mutations: { networkMode: "always" },
  },
});

const router = createHashRouter([
  {
    element: <NewProfileProvider><Shell /></NewProfileProvider>,
    children: [
      { path: "/", element: <DashboardPage /> },
      { path: "/library", element: <LibraryPage /> },
      { path: "/editor/:id?", element: <EditorPage /> },
      { path: "/analyzer/:id?", element: <AnalyzerPage /> },
      { path: "/settings", element: <SettingsPage /> },
      { path: "*", element: <Navigate to="/" replace /> },
    ],
  },
]);

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <QueryClientProvider client={client}>
      <ToastProvider>
        <RouterProvider router={router} />
      </ToastProvider>
    </QueryClientProvider>
  </StrictMode>,
);
