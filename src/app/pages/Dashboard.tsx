import { useState, useEffect } from "react";
import { useNavigate } from "react-router";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { authService, User } from "../services/auth";
import { getHistory, HistoryItem } from "../services/ai";
import { Upload, Zap, Image as ImageIcon, TrendingUp } from "lucide-react";
import { formatDistanceToNow } from "date-fns";

const API_BASE = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export function Dashboard() {
  const navigate = useNavigate();
  const username = authService.getCurrentUsername();

  const [user, setUser] = useState<User | null>(null);
  const [recentActivity, setRecentActivity] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const [u, hist] = await Promise.all([
          authService.getCurrentUser(),
          username ? getHistory(username) : Promise.resolve([]),
        ]);
        setUser(u);
        setRecentActivity(hist.slice(0, 5));
      } catch (e) {
        console.error("[dashboard] failed to load data", e);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [username]);

  if (loading) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="w-8 h-8 border-4 border-blue-900 border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  if (!user) return null;

  const stats = [
    { label: "Total Images Processed", value: user.stats.totalImages, icon: ImageIcon },
    { label: "Models Trained", value: user.stats.modelsTrained, icon: Zap },
    { label: "Corrections Made", value: user.stats.correctionsMade, icon: TrendingUp },
  ];

  return (
    <div className="p-8 max-w-7xl mx-auto space-y-8">
      {/* Welcome Header */}
      <div>
        <h1 className="text-4xl font-bold text-blue-900">
          Welcome back, {user.username}!
        </h1>
        <p className="text-muted-foreground mt-2">
          Here's what's happening with your AI object counter
        </p>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <Card key={stat.label}>
              <CardContent className="p-6">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-sm text-muted-foreground">{stat.label}</p>
                    <p className="text-3xl font-bold mt-2">{stat.value}</p>
                  </div>
                  <div className="p-3 rounded-lg bg-blue-900 text-white">
                    <Icon className="w-6 h-6" />
                  </div>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Quick Actions */}
      <Card>
        <CardHeader>
          <CardTitle>Quick Actions</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <Button
              onClick={() => navigate("/app/count")}
              size="lg"
              className="h-auto py-6 bg-blue-900 hover:bg-blue-800 justify-start"
            >
              <Upload className="w-5 h-5 mr-3" />
              <div className="text-left">
                <div className="font-semibold">Upload Image</div>
                <div className="text-xs opacity-90">Start counting objects</div>
              </div>
            </Button>
            <Button
              onClick={() => navigate("/app/train")}
              size="lg"
              variant="outline"
              className="h-auto py-6 border-2 justify-start"
            >
              <Zap className="w-5 h-5 mr-3" />
              <div className="text-left">
                <div className="font-semibold">Train New Model</div>
                <div className="text-xs text-muted-foreground">Create custom detector</div>
              </div>
            </Button>
          </div>
        </CardContent>
      </Card>

      {/* Recent Activity */}
      <Card>
        <CardHeader className="flex flex-row items-center justify-between">
          <CardTitle>Recent Activity</CardTitle>
          <Button variant="ghost" size="sm" onClick={() => navigate("/app/history")}>
            View All
          </Button>
        </CardHeader>
        <CardContent>
          {recentActivity.length === 0 ? (
            <div className="text-center py-12 text-muted-foreground">
              <ImageIcon className="w-12 h-12 mx-auto mb-3 opacity-50" />
              <p>No activity yet</p>
              <p className="text-sm mt-1">Upload an image to get started!</p>
            </div>
          ) : (
            <div className="space-y-4">
              {recentActivity.map((item) => (
                <div
                  key={item.id}
                  className="flex items-center gap-4 p-4 rounded-lg border hover:bg-gray-50 transition-colors"
                >
                  <div className="w-16 h-16 rounded-lg overflow-hidden bg-gray-100 flex-shrink-0">
                    <img
                      src={`${API_BASE}/uploads/${item.imagePath.split(/[\\/]/).pop()}`}
                      alt={item.objectType}
                      className="w-full h-full object-cover"
                      onError={(e) => { (e.target as HTMLImageElement).style.display = "none"; }}
                    />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="font-medium truncate">{item.objectType}</p>
                    <p className="text-sm text-muted-foreground">
                      Count: {item.correctedCount ?? item.predictedCount}
                      {item.correctedCount && (
                        <span className="text-blue-900 ml-1">(corrected)</span>
                      )}
                    </p>
                  </div>
                  <div className="text-right text-sm text-muted-foreground">
                    {formatDistanceToNow(new Date(item.timestamp), { addSuffix: true })}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}