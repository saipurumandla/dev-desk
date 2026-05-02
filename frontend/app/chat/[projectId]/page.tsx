import { ChatInterface } from "@/components/chat/ChatInterface";
import { ProjectSwitcher } from "@/components/sidebar/ProjectSwitcher";

export default async function ChatPage({ params }: { params: Promise<{ projectId: string }> }) {
  const { projectId } = await params;
  return (
    <div className="h-screen bg-[#09090b] flex">
      <ProjectSwitcher activeProjectId={projectId} />
      <div className="flex-1 flex flex-col overflow-hidden">
        <header className="border-b border-zinc-800 px-6 py-3 shrink-0">
          <h1 className="text-sm font-medium text-zinc-300">Dev Desk</h1>
        </header>
        <div className="flex-1 overflow-hidden">
          <ChatInterface projectId={projectId} />
        </div>
      </div>
    </div>
  );
}
