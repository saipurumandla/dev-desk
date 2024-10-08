import { ChatInterface } from "@/components/chat/ChatInterface";
import { ProjectSwitcher } from "@/components/sidebar/ProjectSwitcher";

export default function ChatPage({ params }: { params: { projectId: string } }) {
  return (
    <div className="h-screen bg-[#09090b] flex">
      <ProjectSwitcher activeProjectId={params.projectId} />
      <div className="flex-1 flex flex-col overflow-hidden">
        <header className="border-b border-zinc-800 px-6 py-3 shrink-0">
          <h1 className="text-sm font-medium text-zinc-300">Dev Desk</h1>
        </header>
        <div className="flex-1 overflow-hidden">
          <ChatInterface projectId={params.projectId} />
        </div>
      </div>
    </div>
  );
}
