import { createFileRoute } from "@tanstack/react-router";

import { handleRoboChat } from "@/lib/robo-chat.server";

export const Route = createFileRoute("/api/chat")({
  server: {
    handlers: {
      POST: ({ request }) => handleRoboChat(request),
    },
  },
});
