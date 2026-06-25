import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AppShell } from "@/components/layout/AppShell";
import { RequireAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api/client";
import { formatRelativeTime } from "@/lib/media";
import type { Notification } from "@/lib/types";

export default function NotificationsPage() {
  const [items, setItems] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getNotifications().then(setItems).finally(() => setLoading(false));
  }, []);

  return (
    <RequireAuth>
      <AppShell>
        <h1 className="suq-page-title mb-4">Notifications</h1>
        {loading ? (
          <div className="space-y-2">
            {[1, 2, 3].map((i) => (
              <div key={i} className="h-16 suq-card rounded-xl animate-pulse border" />
            ))}
          </div>
        ) : items.length === 0 ? (
          <p className="text-center py-12 suq-muted-text suq-card border">All caught up!</p>
        ) : (
          <div className="space-y-2">
            {items.map((n) => (
              <div
                key={n.id}
                className={`suq-card rounded-xl border p-4 ${!n.is_read ? "border-l-4 border-l-suq-yellow bg-suq-yellow/5 dark:bg-suq-yellow/10" : ""}`}
              >
                <p className="text-sm text-suq-foreground">{n.message}</p>
                <p className="text-xs suq-muted-text mt-1">{formatRelativeTime(n.timestamp)}</p>
                {n.link && (
                  <Link to={n.link} className="text-xs text-suq-foreground underline mt-1 inline-block">
                    View
                  </Link>
                )}
              </div>
            ))}
          </div>
        )}
      </AppShell>
    </RequireAuth>
  );
}
