import MainLayout from "../MainLayout.jsx";
import Chat from "../pages/chat/Chat.jsx";
import Conversations from "../pages/conversations/Conversations.jsx";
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
        path: "conversations",
        element: <Conversations />,
      },
      {
        path: "chat/:conversation_id",
        element: <Chat />,
      },
      {
        path: "chat",
        element: <Chat />,
      },
    ],
  },
];

export default userRoutes;
