import { createBrowserRouter, Navigate } from "react-router-dom";

import ProtectedRoute from "../../components/ProtectedRoute";
import PublicLayout from "../../components/layout/PublicLayout/PublicLayout.jsx";
import Login from "../../pages/auth/login/Login.jsx";
import Register from "../../pages/auth/register/Register.jsx";
import Download from "../../pages/download/Download.jsx";
import Home from "../../pages/home/Home.jsx";
import userRoutes from "../../pages/user/router/index.jsx";

const router = createBrowserRouter(
  [
    {
      element: <PublicLayout />,
      children: [
        {
          path: "/",
          element: <Home />,
        },
        {
          path: "/download",
          element: <Download />,
        },
        {
          path: "/login",
          element: <Login />,
        },
        {
          path: "/register",
          element: <Register />,
        },
      ],
    },
    {
      element: <ProtectedRoute />,
      children: [...userRoutes],
    },
    {
      path: "*",
      element: <Navigate to="/" replace />,
    },
  ],
  {
    basename: "/NOVA",
  },
);

export default router;
