import { useEffect, useState, useRef } from "react";
import { useSearchParams, Link } from "react-router-dom";
import { Send } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { RequireAuth, useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api/client";
import { mediaUrl, formatRelativeTime } from "@/lib/media";
import type { Conversation, Message } from "@/lib/types";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";

export default function MessagesPage() {
  const { user } = useAuth();
  const [params, setParams] = useSearchParams();
  const activeId = params.get("c") ? Number(params.get("c")) : null;
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [messages, setMessages] = useState<Message[]>([]);
  const [content, setContent] = useState("");
  const [loading, setLoading] = useState(true);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api.getConversations().then(setConversations).finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!activeId) return;
    api.getMessages(activeId).then(setMessages);
    const interval = setInterval(() => {
      api.getMessages(activeId).then(setMessages);
    }, 5000);
    return () => clearInterval(interval);
  }, [activeId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const send = async () => {
    if (!content.trim() || !activeId) return;
    await api.sendMessage(activeId, content.trim());
    setContent("");
    setMessages(await api.getMessages(activeId));
  };

  return (
    <RequireAuth>
      <AppShell>
        <div className="suq-card overflow-hidden flex flex-col h-[calc(100vh-140px)] lg:h-[calc(100vh-120px)]">
          <div className="flex flex-1 min-h-0">
            <div
              className={cn(
                "w-full lg:w-80 border-r border-suq-green/10 dark:border-suq-green/40 overflow-y-auto shrink-0",
                activeId && "hidden lg:block"
              )}
            >
              <div className="p-4 border-b border-suq-green/10 dark:border-suq-green/40">
                <h1 className="font-bold text-suq-foreground">Messages</h1>
              </div>
              {loading ? (
                <p className="p-4 suq-muted-text text-sm">Loading…</p>
              ) : conversations.length === 0 ? (
                <p className="p-4 suq-muted-text text-sm">No conversations yet</p>
              ) : (
                conversations.map((c) => (
                  <button
                    key={c.id}
                    onClick={() => setParams({ c: String(c.id) })}
                    className={cn(
                      "w-full flex items-center gap-3 p-4 text-left hover:bg-suq-yellow/10 border-b border-suq-green/5",
                      activeId === c.id && "bg-suq-yellow/20"
                    )}
                  >
                    <img
                      src={mediaUrl(c.other_user?.profile_pics)}
                      alt=""
                      className="h-11 w-11 rounded-full object-cover shrink-0"
                    />
                    <div className="min-w-0 flex-1">
                      <p className="font-medium text-suq-foreground truncate">
                        {c.other_user?.first_name || c.other_user?.username}
                      </p>
                      <p className="text-xs suq-muted-text truncate">{c.last_message?.content}</p>
                    </div>
                    {(c.unread_count ?? 0) > 0 && (
                      <span className="suq-btn-primary text-xs rounded-full h-5 min-w-5 flex items-center justify-center px-1">
                        {c.unread_count}
                      </span>
                    )}
                  </button>
                ))
              )}
            </div>

            <div className={cn("flex-1 flex flex-col min-w-0", !activeId && "hidden lg:flex")}>
              {!activeId ? (
                <div className="flex-1 flex items-center justify-center suq-muted-text">
                  Select a conversation
                </div>
              ) : (
                <>
                  <div className="p-4 border-b border-suq-green/10 dark:border-suq-green/40 flex items-center gap-3">
                    <button
                      className="lg:hidden text-sm text-suq-foreground"
                      onClick={() => setParams({})}
                    >
                      ← Back
                    </button>
                    <span className="font-semibold text-suq-foreground">
                      {conversations.find((c) => c.id === activeId)?.other_user?.username || "Chat"}
                    </span>
                  </div>
                  <div className="flex-1 overflow-y-auto p-4 space-y-3">
                    {messages.map((m) => {
                      const isMine = m.is_mine ?? (user && m.sender?.id === user.id);
                      return (
                      <div
                        key={m.id}
                        className={cn("flex", isMine ? "justify-end" : "justify-start")}
                      >
                        <div
                          className={cn(
                            "max-w-[75%] rounded-2xl px-4 py-2 text-sm",
                            isMine
                              ? "suq-btn-primary"
                              : "bg-suq-green/10 text-suq-foreground"
                          )}
                        >
                          <p>{m.content}</p>
                          <p className="text-[10px] opacity-60 mt-1">{formatRelativeTime(m.timestamp)}</p>
                        </div>
                      </div>
                    );})}
                    <div ref={bottomRef} />
                  </div>
                  <div className="p-4 border-t border-suq-green/10 dark:border-suq-green/40 flex gap-2">
                    <Input
                      value={content}
                      onChange={(e) => setContent(e.target.value)}
                      placeholder="Type a message…"
                      onKeyDown={(e) => e.key === "Enter" && send()}
                      className="flex-1"
                    />
                    <Button onClick={send} className="suq-btn-primary shrink-0">
                      <Send className="h-4 w-4" />
                    </Button>
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      </AppShell>
    </RequireAuth>
  );
}
