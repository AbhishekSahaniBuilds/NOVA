import { createBrowserRouter, Navigate } from "react-router-dom";

import ProtectedRoute from "../../components/ProtectedRoute";
import Login from "../../pages/auth/login/Login.jsx";
import Register from "../../pages/auth/register/Register.jsx";
import Home from "../../pages/home/Home.jsx";
import userRoutes from "../../pages/user/router/index.jsx";

const router = createBrowserRouter([
  {
    path: "/",
    element: <Home />,
  },
  {
    path: "/login",
    element: <Login />,
  },
  {
    path: "/register",
    element: <Register />,
  },
  {
    element: <ProtectedRoute />,
    children: [...userRoutes],
  },
  {
    path: "*",
    element: <Navigate to="/" replace />,
  },
]);

export default router;
