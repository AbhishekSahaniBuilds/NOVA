import MainLayout from "../MainLayout.jsx";
import Chat from "../pages/chat/Chat.jsx";
import Dashboard from "../pages/dashboard/Dashboard.jsx";

const userRoutes = [
  {
    element: <MainLayout />,
    children: [
      {
        path: "dashboard",
        element: <Dashboard />,
      },
      {
        path: "chat",
        element: <Chat />,
      },
    ],
  },
];

export default userRoutes;
