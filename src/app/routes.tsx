import { createBrowserRouter, Navigate } from "react-router";
import { Welcome } from "./pages/Welcome";
import { Dashboard } from "./pages/Dashboard";
import { CountObjects } from "./pages/CountObjects";
import { TrainModel } from "./pages/TrainModel";
import { History } from "./pages/History";
import { AppLayout } from "./components/AppLayout";

// Protected route wrapper
function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const currentUser = localStorage.getItem("currentUser");
  
  if (!currentUser) {
    return <Navigate to="/" replace />;
  }
  
  return <>{children}</>;
}

export const router = createBrowserRouter([
  {
    path: "/",
    element: <Welcome />,
  },
  {
    path: "/app",
    element: (
      <ProtectedRoute>
        <AppLayout />
      </ProtectedRoute>
    ),
    children: [
      {
        index: true,
        element: <Dashboard />,
      },
      {
        path: "count",
        element: <CountObjects />,
      },
      {
        path: "train",
        element: <TrainModel />,
      },
      {
        path: "history",
        element: <History />,
      },
    ],
  },
]);
