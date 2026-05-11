import { ChatInterface } from "@/components/chat/ChatInterface";
import { AppShell } from "@/components/shell/AppShell";

export default async function ChatPage({ params }: { params: Promise<{ projectId: string }> }) {
  const { projectId } = await params;
  return (
    <AppShell section="chat" projectId={projectId}>
      <ChatInterface projectId={projectId} />
    </AppShell>
  );
}
