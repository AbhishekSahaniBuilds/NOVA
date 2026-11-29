import MainLayout from "../MainLayout.jsx";
import Chat from "../pages/chat/Chat.jsx";
import EmptyChat from "../pages/chat/EmptyChat.jsx";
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
        element: <EmptyChat />,
      },
    ],
  },
];

export default userRoutes;
