import Link from "next/link";

export default function Home() {
  return (
    <div className="flex h-screen items-center justify-center">
      <div className="text-center space-y-4">
        <h1 className="text-3xl font-semibold tracking-tight text-zinc-50">Dev Desk</h1>
        <p className="text-zinc-400 text-sm">Developer knowledge &amp; ops copilot</p>
        <Link
          href="/projects"
          className="inline-block mt-4 px-4 py-2 rounded-lg bg-indigo-500 hover:bg-indigo-600 text-white text-sm font-medium transition-colors"
        >
          Open Projects
        </Link>
      </div>
    </div>
  );
}
