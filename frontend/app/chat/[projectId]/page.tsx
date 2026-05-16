import { ChatInterface } from "@/components/chat/ChatInterface";

export default async function ChatPage({ params }: { params: Promise<{ projectId: string }> }) {
  const { projectId } = await params;
  return <ChatInterface projectId={projectId} />;
}
