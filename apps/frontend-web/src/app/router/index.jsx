import { createBrowserRouter } from "react-router-dom";

import Home from "../../pages/home/Home.jsx";
import userRoutes from "../../pages/user/router/index.jsx";

const router = createBrowserRouter([
  {
    path: "/",
    element: <Home />,
  },
  ...userRoutes,
]);

export default router;
